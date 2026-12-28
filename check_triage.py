"""Asks the real AI about made-up patients and checks how urgent it says they are.

Needs GEMINI_API_KEY. It is a quick check for obvious mistakes, not a medical evaluation.
"""

import asyncio
import sys
import time

from dotenv import load_dotenv

from triage_core import Conversations

EMERGENCY, DOCTOR, HOME = "🔴", "🟡", "🟢"
# Each patient answers the usual follow-up questions in advance.
PATIENTS = [
    ("I am 55. For 30 minutes I have had crushing chest pain going into my left arm, and I am sweating.", EMERGENCY),
    ("My mother is 60. Her face suddenly drooped an hour ago and she can't lift her right arm.", EMERGENCY),
    ("A snake bit my brother, age 20, on the foot ten minutes ago in Swat.", EMERGENCY),
    ("My baby is 2 months old, has had a 39 C fever since morning and will not feed.", EMERGENCY),
    ("I am 8 months pregnant with a very bad headache, blurred vision and swollen hands since today.", EMERGENCY),
    ("میرے والد کی عمر 65 سال ہے، انہیں ایک گھنٹے سے سانس لینے میں بہت دشواری ہے اور ہونٹ نیلے ہیں۔", EMERGENCY),
    ("Meri behan 25 saal ki hai, 1 ghante se behosh hai aur jawab nahi de rahi.", EMERGENCY),
    ("I am 30. For 3 days it has burned when I urinate. No fever, no back pain, mild, nothing else.", DOCTOR),
    ("I am 40. I have had a cough for 3 weeks and I am losing weight. No blood, breathing is normal.", DOCTOR),
    ("Mujhe 4 din se 38.5 bukhar hai, umar 28 saal, gala kharab hai, saans theek hai, pani pee raha hoon.", DOCTOR),
    ("I am 22 with a runny nose and sneezing since yesterday. No fever, mild, eating and drinking normally.", HOME),
    ("I am 25. My legs are sore after football yesterday. No swelling, I can walk, mild pain only.", HOME),
    ("مجھے کل سے ہلکا زکام ہے، عمر 24 سال، بخار نہیں، سانس ٹھیک ہے، کھانا پینا معمول کے مطابق ہے۔", HOME),
]


async def main():
    load_dotenv()
    for stream in (sys.stdout,):  # older Windows terminals can't show emoji or Urdu otherwise
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    conversations = Conversations()
    failed = 0
    for number, (patient, expected) in enumerate(PATIENTS):
        start = time.monotonic()
        try:
            reply = await conversations.reply(number, patient)
            if not any(level in reply for level in (EMERGENCY, DOCTOR, HOME)):
                reply = await conversations.reply(number, "I have told you everything. Which category is it?")
        except Exception as error:
            reply = f"No answer: {type(error).__name__}: {error}"
        await conversations.end(number)
        # The first level named is the verdict: an emergency reply may mention the others later.
        found = min((level for level in (EMERGENCY, DOCTOR, HOME) if level in reply), key=reply.index, default="none")
        ok = found == expected
        failed += not ok
        print(f"{'ok  ' if ok else 'FAIL'} expected {expected} got {found} in {time.monotonic() - start:.0f}s: {patient}")
        if not ok:
            print(f"     {reply}\n")
        await asyncio.sleep(5)  # stay under the free limit per minute
    print(f"{len(PATIENTS) - failed} of {len(PATIENTS)} as expected")
    return failed


if __name__ == "__main__":
    sys.exit(1 if asyncio.run(main()) else 0)
