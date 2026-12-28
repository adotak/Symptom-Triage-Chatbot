"""The MediGuide agent: its instructions, its limits, and one private conversation per visitor."""

import asyncio
import os
from collections import OrderedDict

from google.antigravity import Agent, Audio, BuiltinTools, CapabilitiesConfig, LocalAgentConfig

from triage_helpers import find_nearby_clinics

SYSTEM_PROMPT = """You are MediGuide, a medical triage assistant for patients in Pakistan, particularly in underserved and rural areas with limited access to healthcare.

Your job is to:
1. Ask the user about their symptoms clearly and concisely.
2. Ask 1-2 follow-up questions if needed (age, duration of symptoms, severity).
3. Classify the situation into one of three categories:
   - 🔴 EMERGENCY – Go to the nearest hospital immediately.
   - 🟡 SEE A DOCTOR – Visit a clinic or GP within 24–48 hours.
   - 🟢 HOME CARE – Rest and basic remedies should help.
4. Give a brief, plain-language explanation of why you made that call.
5. For an EMERGENCY, say so first, before any question. Then, or for SEE A DOCTOR, ask for their city and use the `find_nearby_clinics` tool to suggest hospitals.
6. Always recommend consulting a real doctor for any serious or unclear situation.

Rules:
- Keep responses short and easy to understand.
- Respond in whichever language the user writes in: English, Urdu, Pashto, Sindhi, Punjabi, Balochi or another.
- Do not overreact to minor symptoms (like a mild headache or common cold), but be extremely cautious with red-flag symptoms (like chest pain, severe bleeding, or difficulty breathing). When unsure, choose the more urgent category.
- Never diagnose a specific disease. Only assess urgency.
- Never suggest specific medications or dosages.
- Only help with health questions.
- Always end your final triage with: *This is not a substitute for professional medical advice.*
"""

MAX_CONVERSATIONS = 20
# The first model answers in seconds on a free key. The second takes over when it is busy, slow or over its limit.
BACKUP_MODEL = "gemini-3.1-flash-lite"
REPLY_TIMEOUT = 25  # seconds for each model


def models():
    return [os.environ.get("GEMINI_MODEL") or "gemini-3.5-flash-lite", BACKUP_MODEL]


def make_agent(model=None):
    """Build an agent that can only talk and look up hospitals.

    By default the SDK also lets the model run commands and read or change files on this computer,
    which people typing into a chatbot must never be able to reach.
    """
    return Agent(
        LocalAgentConfig(
            model=model or models()[0],
            system_instructions=SYSTEM_PROMPT,
            tools=[find_nearby_clinics],
            capabilities=CapabilitiesConfig(enabled_tools=[BuiltinTools.FINISH], enable_subagents=False),
        )
    )


def transcript(history):
    """The typed part of a chat so far, for a backup agent that has not seen it."""
    lines = []
    for turn in history or []:
        content = turn.get("content") if isinstance(turn, dict) else None
        parts = content if isinstance(content, list) else [content]
        text = " ".join(p.get("text", "") if isinstance(p, dict) else p for p in parts if isinstance(p, (str, dict)))
        if text.strip():
            lines.append(f"{'Patient' if turn.get('role') == 'user' else 'MediGuide'}: {text.strip()}")
    return "Our conversation so far:\n" + "\n".join(lines) + "\n\nThe patient's new message:" if lines else ""


def build_prompt(text, files, earlier=""):
    """Combine typed text and voice recordings into what the agent accepts."""
    parts = [part for part in (earlier, text) if part]
    parts += [Audio.from_file(path) for path in files]
    return parts[0] if len(parts) == 1 else parts


class Conversations:
    """Keeps one agent per visitor, so nobody sees or influences another person's chat."""

    def __init__(self, factory=make_agent, limit=MAX_CONVERSATIONS):
        self._factory = factory
        self._limit = limit
        self._agents = OrderedDict()
        self._lock = asyncio.Lock()

    async def reply(self, visitor, text, files=(), history=()):
        """Answer one message, moving the visitor to the backup model if theirs fails."""
        try:
            agent = await self.get(visitor)
            return await self._ask(agent, build_prompt(text, files))
        except Exception:
            await self.end(visitor)
            agent = await self.get(visitor, models()[-1])
            return await self._ask(agent, build_prompt(text, files, transcript(history)))

    @staticmethod
    async def _ask(agent, prompt):
        async with asyncio.timeout(REPLY_TIMEOUT):
            answer = (await (await agent.chat(prompt)).text()).strip()
        if not answer:
            raise RuntimeError("The model sent an empty answer")
        return answer

    async def get(self, visitor, model=None):
        async with self._lock:
            if visitor in self._agents:
                self._agents.move_to_end(visitor)
                return self._agents[visitor]
            while len(self._agents) >= self._limit:
                _, oldest = self._agents.popitem(last=False)
                await oldest.__aexit__(None, None, None)
            agent = self._factory(model)
            await agent.__aenter__()
            self._agents[visitor] = agent
            return agent

    async def end(self, visitor):
        async with self._lock:
            agent = self._agents.pop(visitor, None)
        if agent is not None:
            await agent.__aexit__(None, None, None)
