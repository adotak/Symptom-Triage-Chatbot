"""The MediGuide agent: its instructions, its limits, and one private conversation per visitor."""

import asyncio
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


def make_agent():
    """Build an agent that can only talk and look up hospitals.

    By default the SDK also lets the model run commands and read or change files on this computer,
    which people typing into a chatbot must never be able to reach.
    """
    return Agent(
        LocalAgentConfig(
            system_instructions=SYSTEM_PROMPT,
            tools=[find_nearby_clinics],
            capabilities=CapabilitiesConfig(enabled_tools=[BuiltinTools.FINISH], enable_subagents=False),
        )
    )


def build_prompt(text, files):
    """Combine typed text and voice recordings into what the agent accepts."""
    parts = [text] if text else []
    parts += [Audio.from_file(path) for path in files]
    return parts[0] if len(parts) == 1 else parts


class Conversations:
    """Keeps one agent per visitor, so nobody sees or influences another person's chat."""

    def __init__(self, factory=make_agent, limit=MAX_CONVERSATIONS):
        self._factory = factory
        self._limit = limit
        self._agents = OrderedDict()
        self._lock = asyncio.Lock()

    async def get(self, visitor):
        async with self._lock:
            if visitor in self._agents:
                self._agents.move_to_end(visitor)
                return self._agents[visitor]
            while len(self._agents) >= self._limit:
                _, oldest = self._agents.popitem(last=False)
                await oldest.__aexit__(None, None, None)
            agent = self._factory()
            await agent.__aenter__()
            self._agents[visitor] = agent
            return agent

    async def end(self, visitor):
        async with self._lock:
            agent = self._agents.pop(visitor, None)
        if agent is not None:
            await agent.__aexit__(None, None, None)
