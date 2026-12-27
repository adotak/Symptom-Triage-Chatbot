"""Pure helpers used by the MediGuide interfaces."""

import re

UNAVAILABLE = (
    "MediGuide is temporarily unavailable. Please contact a healthcare "
    "professional or your nearest hospital directly."
)

# Signs that need a hospital now, in English, Urdu and Roman Urdu. This check runs without the AI, so it
# still works when the AI is offline or wrong. It is a safety net, not a complete list.
RED_FLAGS = re.compile(
    r"chest (?:pain|pressure|tightness)|pain in (?:my |the )?chest"
    r"|(?:can(?:'|no)?t|cannot|unable to|difficulty|trouble|hard to) breath|short(?:ness)? of breath"
    r"|unconscious|passed out|not waking|won't wake|seizure|convulsion"
    r"|(?:severe|heavy|won't stop|can't stop|non-?stop) bleeding|bleeding (?:heavily|a lot)"
    r"|(?:vomit|cough)(?:ing|ed)? (?:up )?blood"
    r"|face (?:is )?droop|slurred speech|(?:one side|arm|leg).{0,20}(?:numb|paralys|paralyz)"
    r"|snake ?bite|bitten by a snake|poison(?:ed|ing)|swallowed (?:bleach|acid|poison)|overdose"
    r"|suicid|kill (?:myself|himself|herself)"
    r"|s(?:ee|i)n[ae]y? (?:me(?:in|n)?|mai?n) d[au]r[a]?d|saa?ns (?:nahi|nahin|lene|rukk?)|behosh"
    r"|سینے میں درد|سانس (?:نہیں|لینے|رک)|بے ?ہوش|سانپ|زہر|دورہ پڑ|خون (?:کی الٹی|نہیں رک|بہت بہ)|خودکشی",
    re.IGNORECASE,
)
# Only a denial right before the symptom counts ("no chest pain"), so doubt always leads to a warning.
NEGATED = re.compile(
    r"(?:\bno|\bnot|\bnever|n't|\bwithout|\bdenies)\s+(?:(?:any|having|have|had|got|more|a)\s+){0,2}$", re.IGNORECASE
)
EMERGENCY_NOTICE = (
    "🔴 **This can be an emergency. Go to the nearest hospital now, or call Rescue 1122 or Edhi 115.** "
    "Don't wait for a reply here.\n\n"
    "🔴 **یہ ایمرجنسی ہو سکتی ہے۔ فوراً قریبی ہسپتال جائیں یا ریسکیو 1122 یا ایدھی 115 پر کال کریں۔**"
)

HOSPITALS_BY_CITY = {
    "karachi": (
        "1. Aga Khan University Hospital\n"
        "2. Liaquat National Hospital\n"
        "3. Jinnah Postgraduate Medical Centre (JPMC)"
    ),
    "lahore": (
        "1. Mayo Hospital\n"
        "2. Jinnah Hospital\n"
        "3. Services Hospital"
    ),
    "islamabad": (
        "1. Shifa International Hospital\n"
        "2. Pakistan Institute of Medical Sciences (PIMS)\n"
        "3. Quaid-e-Azam International Hospital"
    ),
    "peshawar": (
        "1. Lady Reading Hospital\n"
        "2. Khyber Teaching Hospital\n"
        "3. Hayatabad Medical Complex"
    ),
    "quetta": (
        "1. Bolan Medical Complex Hospital\n"
        "2. Civil Hospital Quetta\n"
        "3. Akram Hospital"
    ),
}


def find_nearby_clinics(location: str) -> str:
    """Return known hospitals for a city, with a safe fallback for other areas."""
    location = str(location or "").strip()
    normalized_location = location.casefold()
    for city, hospitals in HOSPITALS_BY_CITY.items():
        if city in normalized_location:
            return f"Here are some major hospitals in {city.title()}:\n{hospitals}"

    return (
        f"I couldn't find specific hospitals in my database for '{location}'. "
        "Please search Google Maps for 'hospitals near me' or proceed to your "
        "nearest district hospital."
    )


def emergency_notice(text) -> str:
    """Return an emergency notice if the text mentions a red-flag symptom, else an empty string."""
    text = str(text or "").replace("’", "'")
    for match in RED_FLAGS.finditer(text):
        if not NEGATED.search(text[: match.start()]):
            return EMERGENCY_NOTICE
    return ""


def split_message(message) -> tuple[str, list[str]]:
    """Split Gradio input into its text and the paths of any uploaded files."""
    if not isinstance(message, dict):
        return str(message or "").strip(), []

    paths = []
    for uploaded_file in message.get("files") or []:
        if isinstance(uploaded_file, dict):
            uploaded_file = uploaded_file.get("path") or uploaded_file.get("name")
        elif hasattr(uploaded_file, "path"):
            uploaded_file = uploaded_file.path
        if uploaded_file and str(uploaded_file).strip():
            paths.append(str(uploaded_file).strip())
    return str(message.get("text") or "").strip(), paths
