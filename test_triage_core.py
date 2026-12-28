import unittest

from google.antigravity import BuiltinTools

import triage_core
import triage_web


class FakeAgent:
    def __init__(self, model=None):
        self.model = model
        self.heard = []
        self.closed = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        self.closed = True

    async def chat(self, prompt):
        self.heard.append(prompt)
        return self

    async def text(self):
        return f"heard {len(self.heard)}"


class Request:
    def __init__(self, session_hash):
        self.session_hash = session_hash


async def last_reply(message, history, visitor):
    reply = None
    async for reply in triage_web.chat_fn({"text": message, "files": []}, history, Request(visitor)):
        pass
    return reply


class ConversationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        triage_web.conversations = triage_core.Conversations(FakeAgent, limit=2)

    async def test_visitors_never_share_a_conversation(self):
        await last_reply("I have a rash", [], "a")
        await last_reply("I have a cough", [], "b")
        a, b = await triage_web.conversations.get("a"), await triage_web.conversations.get("b")
        self.assertEqual((a.heard, b.heard), (["I have a rash"], ["I have a cough"]))

    async def test_a_chat_remembers_and_clearing_it_forgets(self):
        self.assertEqual(await last_reply("one", [], "a"), "heard 1")
        self.assertEqual(await last_reply("two", ["earlier"], "a"), "heard 2")
        self.assertEqual(await last_reply("three", [], "a"), "heard 1")

    async def test_oldest_conversation_is_closed_at_the_limit(self):
        first = await triage_web.conversations.get("a")
        await triage_web.conversations.get("b")
        await triage_web.conversations.get("c")
        self.assertTrue(first.closed)

    async def test_emergency_advice_survives_an_ai_outage(self):
        def broken(model):
            raise ConnectionError("offline")

        triage_web.conversations = triage_core.Conversations(broken)
        reply = await last_reply("chest pain", [], "a")
        self.assertIn("1122", reply)
        self.assertIn("temporarily unavailable", reply)


    async def test_backup_model_takes_over_and_knows_the_chat(self):
        class Busy(FakeAgent):
            async def chat(self, prompt):
                if self.model is None:
                    raise ConnectionError("503")
                return await super().chat(prompt)

        triage_web.conversations = triage_core.Conversations(Busy)
        history = [
            {"role": "user", "content": [{"type": "text", "text": "I have a fever"}]},
            {"role": "assistant", "content": "For how long?"},
        ]
        self.assertEqual(await last_reply("three days", history, "a"), "heard 1")
        agent = await triage_web.conversations.get("a")
        self.assertEqual(agent.model, triage_core.BACKUP_MODEL)
        self.assertIn("Patient: I have a fever\nMediGuide: For how long?", agent.heard[0][0])
        self.assertEqual(agent.heard[0][1], "three days")


class AgentLimitsTests(unittest.TestCase):
    def test_agent_cannot_touch_the_computer(self):
        config = triage_core.make_agent()._config
        self.assertEqual(config.capabilities.enabled_tools, [BuiltinTools.FINISH])


if __name__ == "__main__":
    unittest.main()
