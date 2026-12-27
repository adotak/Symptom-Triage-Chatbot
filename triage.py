"""MediGuide in the terminal."""

import asyncio

from dotenv import load_dotenv

from triage_core import make_agent
from triage_helpers import UNAVAILABLE, emergency_notice


async def main():
    load_dotenv()
    async with make_agent() as agent:
        print("MediGuide – Type your symptoms. Type 'quit' to exit.\n")
        while True:
            try:
                user_input = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return
            if user_input.lower() in {"quit", "exit"}:
                return
            if not user_input:
                continue
            notice = emergency_notice(user_input)
            if notice:
                print(f"\n{notice}")
            try:
                reply = await (await agent.chat(user_input)).text()
            except Exception:
                reply = UNAVAILABLE
            print(f"\nMediGuide: {reply}\n")


if __name__ == "__main__":
    asyncio.run(main())
