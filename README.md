# MediGuide 🩺

An AI-powered symptom triage chatbot designed for patients in Pakistan, particularly in underserved and rural areas with limited access to healthcare.

## What it does
MediGuide takes your symptoms as input and classifies the urgency into one of three categories:
- 🔴 **EMERGENCY** – Go to the nearest hospital immediately
- 🟡 **SEE A DOCTOR** – Visit a clinic or GP within 24–48 hours
- 🟢 **HOME CARE** – Rest and basic remedies should help

Supports both **English and Urdu**.

## Features
- Urgency in three levels, in the language you write in (English, Urdu, Pashto, Sindhi, Punjabi, Balochi)
- **Instant emergency warning:** red-flag symptoms such as chest pain or trouble breathing show the emergency numbers at
  once in English and Urdu, even if the AI is slow or offline
- Voice input in the web version
- Major hospitals for Karachi, Lahore, Islamabad, Peshawar and Quetta
- Each visitor has a private conversation, and symptoms are never written to the logs
- The AI can only talk and look up hospitals. The SDK's file and command tools are turned off

## Tech stack
Python, Google Antigravity SDK (Gemini) and Gradio.

## Setup

Needs Python 3.11 or newer.

```bash
git clone https://github.com/adotak/Symptom-Triage-Chatbot.git
cd Symptom-Triage-Chatbot
pip install -r requirements.txt
```

Create a `.env` file with a free key from [Google AI Studio](https://aistudio.google.com):

```
GEMINI_API_KEY=your_gemini_api_key_here
```

It uses Gemini 3.5 Flash-Lite (set `GEMINI_MODEL` to change it) and moves to a second model when that one is busy.

Then run one of:

```bash
python triage_web.py    # web version, with voice input
python triage.py        # terminal version
```

Run the tests with `python -m unittest`. They don't need an API key. `python check_triage.py` does: it asks the real AI
about 13 made-up patients and checks how urgent it says they are.

| File | Contents |
|---|---|
| `triage_web.py`, `triage.py` | The web and terminal versions |
| `triage_core.py` | The agent, its limits and one conversation per visitor |
| `triage_helpers.py` | Red-flag check and hospital list, with no AI |
| `check_triage.py` | Tries the real AI on made-up patients |

## Check on made-up patients

On 28 December 2026 the AI gave the expected urgency for all 13 made-up patients in `check_triage.py`: 7 emergencies,
3 for a doctor and 3 for home care, in English, Urdu and Roman Urdu. This catches obvious mistakes. It does not show that
MediGuide is safe for real patients.

## Limits
- The red-flag check is a safety net, not a complete list of emergencies.
- It has not been tested with patients or reviewed by doctors.

## Disclaimer
This is not a substitute for professional medical advice. In an emergency, go to the nearest hospital or call
Rescue 1122.

## Author
Ahmad Aziz, Computer Science student at UET Peshawar

## Next steps
- Clinic finder that covers more cities
- Review of the red-flag list by a doctor
