"""MediGuide in the terminal."""

import asyncio
import sys

from dotenv import load_dotenv

from triage_core import Conversations
from triage_helpers import UNAVAILABLE, emergency_notice


async def main():
    load_dotenv()
    for stream in (sys.stdout,):  # older Windows terminals can't show emoji or Urdu otherwise
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    conversations = Conversations()
    history = []
    print("MediGuide – Type your symptoms. Type 'quit' to exit.\n")
    try:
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
                reply = await conversations.reply("terminal", user_input, history=history)
            except Exception:
                reply = UNAVAILABLE
            history += [{"role": "user", "content": user_input}, {"role": "assistant", "content": reply}]
            print(f"\nMediGuide: {reply}\n")
    finally:
        await conversations.end("terminal")


if __name__ == "__main__":
    asyncio.run(main())
