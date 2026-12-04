"""Language packs: one module per language you can practise.

Each pack (es.py, en.py, fr.py) holds everything that language needs:
- the conversation rules, levels, topics and role-plays, in that language
- the phrases for memory, greetings and the characters' local "now"
- the voices and the people you can talk to

To add a language, copy a pack, translate it, write its people, and add it to
PACKS below.
"""

from . import en, es, fr

PACKS = {p.CODE: p for p in (es, en, fr)}
DEFAULT = "es"


def get(code: str | None):
    return PACKS.get(code or "") or PACKS[DEFAULT]


# Your own language: corrections, explanations and translations come back in it.
# (The app's interface is translated into Spanish, English and French.)
NATIVE = [
    ("en", "English", "English"),
    ("es", "Español", "Spanish"),
    ("fr", "Français", "French"),
    ("de", "Deutsch", "German"),
    ("it", "Italiano", "Italian"),
    ("pt", "Português", "Portuguese"),
    ("nl", "Nederlands", "Dutch"),
    ("pl", "Polski", "Polish"),
    ("ru", "Русский", "Russian"),
    ("uk", "Українська", "Ukrainian"),
    ("tr", "Türkçe", "Turkish"),
    ("ar", "العربية", "Arabic"),
    ("hi", "हिन्दी", "Hindi"),
    ("zh", "中文", "Chinese"),
    ("ja", "日本語", "Japanese"),
    ("ko", "한국어", "Korean"),
]
NATIVE_NAMES = {code: english for code, _, english in NATIVE}


def native_name(code: str | None) -> str:
    """English name of the learner's language (for the helper prompts)."""
    return NATIVE_NAMES.get(code or "", "English")
