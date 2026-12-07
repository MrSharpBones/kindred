"""Prompts: builds the conversation's system prompt from a language pack
(langs/<code>.py), plus the helper tasks (corrections, translations, session
review), which are written in English and answer in the learner's language."""

# Level and topic ids are shared by every language; each pack has the words.
LEVEL_IDS = ["principiante", "intermedio", "avanzado", "nativo"]
LEVEL_CEFR = {  # for the helper prompts
    "principiante": "beginner, A1–A2",
    "intermedio": "intermediate, B1",
    "avanzado": "advanced, B2",
    "nativo": "near-native, C1",
}
# roleplay: you meet in a role (waiter, doctor…), as strangers; memories aren't used.
SCENARIO_IDS = ["libre", "dia", "profundo", "debate", "cultura", "tema",
                "cafe", "restaurante", "viaje", "direcciones", "medico", "compras", "piso", "entrevista"]
ROLEPLAY = {"cafe", "restaurante", "viaje", "direcciones", "medico", "compras", "piso", "entrevista"}

DEFAULT_LEVEL = "intermedio"
DEFAULT_SCENARIO = "libre"
# How much the person says in each turn (the pack's LENGTHS fill RULES' {length}).
LENGTH_IDS = ["corta", "normal", "larga"]
DEFAULT_LENGTH = "normal"
TOPIC_MAX = 200
# Small models drift past the length rule, so the reply is also cut after this many
# sentences (one spare, so a closing question isn't lost).
MAX_SENTENCES = {"corta": 3, "normal": 5, "larga": 8}


def level_id(key: str | None) -> str:
    return key if key in LEVEL_IDS else DEFAULT_LEVEL


def scenario_id(key: str | None) -> str:
    return key if key in SCENARIO_IDS else DEFAULT_SCENARIO


def length_id(key: str | None) -> str:
    return key if key in LENGTH_IDS else DEFAULT_LENGTH


def remind_length(L, messages: list, length: str | None) -> None:
    """Repeat the length rule after the learner's latest words, where a small model
    still heeds it (a rule deep in a long system prompt gets forgotten)."""
    note = L.T.get("remind_" + length_id(length))
    if note and messages and messages[-1]["role"] == "user":
        messages[-1] = {**messages[-1], "content": messages[-1]["content"] + "\n\n" + note}


def custom_topic(settings: dict) -> str:
    """The topic the learner wrote, on one line; empty unless they chose 'Your own topic'."""
    if settings.get("scenario") != "tema":
        return ""
    return " ".join(str(settings.get("topic") or "").split())[:TOPIC_MAX]


def chat_scenario(settings: dict) -> str:
    """'Your own topic' with nothing written is a free chat."""
    sc = scenario_id(settings.get("scenario"))
    return "libre" if sc == "tema" and not custom_topic(settings) else sc


def is_roleplay(scenario: str | None) -> bool:
    return scenario_id(scenario) in ROLEPLAY


def level_label(settings: dict) -> str:
    return LEVEL_CEFR[level_id(settings.get("level"))]


# ── The conversation ─────────────────────────────────────────────────────────

def _relationship(L, memory: dict | None, name: str = "") -> str:
    T = L.T
    n = (memory or {}).get("conversations", 0)
    if n == 0:
        return T["rel_first"].format(ask="" if name else T["rel_ask"])
    stage = T["rel_some"] if n < 3 else T["rel_well"]
    return (T["rel_count_1"] if n == 1 else T["rel_count_n"]).format(n=n, stage=stage)


def days_since(iso: str | None) -> int | None:
    from datetime import date
    try:
        return (date.today() - date.fromisoformat((iso or "")[:10])).days
    except ValueError:
        return None


def ago(L, iso: str | None) -> str:
    """'today', 'yesterday', '5 days ago', '3 weeks ago'… in the pack's language."""
    days = days_since(iso)
    if days is None:
        return ""
    if days <= 0:
        return L.T["ago_today"]
    if days == 1:
        return L.T["ago_yesterday"]
    if days < 14:
        return L.T["ago_days"].format(n=days)
    if days < 60:
        return L.T["ago_weeks"].format(n=days // 7)
    return L.T["ago_months"].format(n=days // 30)


def _memory_block(L, memory: dict | None) -> str:
    if not memory or not memory.get("conversations"):
        return ""
    T = L.T
    out = [T["mem_head"]]
    if memory.get("student_name"):
        out.append(T["mem_name"].format(name=memory["student_name"]))
    out += [f"- {f}" for f in memory.get("about_student", [])]
    if memory.get("told_student"):
        out.append(T["mem_told"])
        out += [f"- {f}" for f in memory["told_student"]]
    if memory.get("relationship"):
        out.append(T["mem_rel"].format(r=memory["relationship"]))
    earlier = memory.get("episodes", [])[:-1][-7:]
    if earlier:
        out.append(T["mem_earlier"])
        out += [T.get("mem_episode", "- {when}: {s}").format(when=ago(L, e.get("date")), s=e.get("summary", ""))
                for e in earlier]
    if memory.get("last_conversation"):
        when = ago(L, memory.get("last_talk"))
        out.append(T["mem_last"].format(when=when, s=memory["last_conversation"]) if when
                   else T["mem_last_plain"].format(s=memory["last_conversation"]))
        if (days_since(memory.get("last_talk")) or 0) >= 14:
            out.append(T["mem_long"])
    if memory.get("follow_ups"):
        out.append(T["mem_follow"] + "; ".join(memory["follow_ups"]))
    return "\n".join(out)


def system_prompt(L, character: dict, level: str | None, scenario: str | None,
                  gender: str | None = None, memory: dict | None = None, today: str = "",
                  now: str = "", student_name: str = "", topic: str = "",
                  length: str | None = None) -> str:
    T = L.T
    who = L.GENDER.get(gender or "", "")
    situation = L.SCENARIOS[scenario_id(scenario)]["prompt"].replace("{topic}", topic)
    parts = [character["profile"], L.RULES.replace("{length}", L.LENGTHS[length_id(length)]),
             T["level"].format(level=L.LEVELS[level_id(level)], gender=who).rstrip(),
             T["situation"].format(s=situation)]
    if now:
        parts.append(now)
    if today:
        parts.append(T["today"].format(t=today))
    if not is_roleplay(scenario):
        if student_name:
            parts.append(T["name"].format(name=student_name))
        parts.append(_relationship(L, memory, student_name))
        if block := _memory_block(L, memory):
            parts.append(block)
    return "\n\n".join(parts)


def start_trigger(L, scenario: str | None, memory: dict | None = None, name: str = "") -> str:
    T = L.T
    sc = scenario_id(scenario)
    name = name or (memory or {}).get("student_name", "")
    if not is_roleplay(sc) and memory and memory.get("conversations"):
        greet = T["greet_name"].format(name=name) if name else T["greet_noname"]
        extra = T["trigger_known"].format(greet=greet)
    else:
        extra = ""
    return T["trigger"].format(opening=L.SCENARIOS[sc]["opening"], extra=extra)


# ── Helper tasks (in English; feedback comes back in the learner's language) ──

CORRECTION_SYSTEM = """You are an expert {target} teacher. You review ONE thing a learner of {target} ({level}) just said out loud, in {target}, in a conversation. The learner's own language is {native}: use it ONLY for the explanation. They are talking with someone from {where}, so accept that region's usage as correct (for example its tenses, slang and forms of address). {accept}
The text comes from speech recognition, so IGNORE capitalization, punctuation, missing accent marks, and obvious transcription glitches. Judge only grammar, vocabulary, and naturalness. Short answers like {short_ok} are correct.

Return JSON with:
- status: "error" if there is ANY grammar or vocabulary mistake: {mistakes}, wrong conjugation or tense, wrong agreement, wrong article, wrong or missing preposition, or a wrong word. "natural" ONLY if every word is grammatically correct but a native speaker would phrase it differently. "correct" if a native speaker could say it exactly like that.
- corrected: the corrected or more natural version, IN {target_upper} (never translated), as plain text (no asterisks or markdown), keeping the learner's meaning and style. If correct, repeat the original {target} sentence with proper punctuation and accents.
- explanation: if not correct, one or two short sentences IN {native_upper} explaining EVERY fix you made. If correct, a brief encouraging note in {native} (max 8 words)."""

CORRECTION_SCHEMA = {
    "type": "object",
    "properties": {
        "status": {"type": "string", "enum": ["correct", "natural", "error"]},
        "corrected": {"type": "string"},
        "explanation": {"type": "string"},
    },
    "required": ["status", "corrected", "explanation"],
}

TRANSLATE_TEXT = "Translate the following {target} into natural {native}. Reply with only the translation."

TRANSLATE_WORD = (
    "{target} word or phrase: «{word}»\nSentence: «{context}»\n\n"
    "Give a very short {native} gloss for it as used in this sentence (1–6 words). "
    "If it is a verb form, add the infinitive and the form in parentheses, e.g. {examples}. "
    "Reply with only the gloss, no asterisks."
)

REVIEW_SYSTEM = """You are an encouraging but honest {target} teacher. Below is a spoken practice conversation between a learner of {target} ({level}), whose own language is {native}, and their conversation partner {partner}, plus the sentence-level corrections that were flagged during the session.
Write a session review IN {native_upper} ({target} only for examples and vocabulary). Return JSON with:
- summary: 2–3 sentences on how the learner did and what the conversation covered.
- strengths: 2–4 specific things the learner did well.
- mistakes: up to 6 recurring mistake PATTERNS (group similar errors), each with: pattern (short name, e.g. "{pattern_example}"), example (what the learner said), fix (the correct {target}), and tip (one short sentence in {native}).
- vocabulary: 6–12 useful {target} words or phrases from this conversation, or ones the learner needed, each with word (in {target}) and meaning (in {native}).
- next_steps: 2–3 concrete suggestions for the next session.
If the learner said very little, keep the lists short."""

REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "strengths": {"type": "array", "items": {"type": "string"}},
        "mistakes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "example": {"type": "string"},
                    "fix": {"type": "string"},
                    "tip": {"type": "string"},
                },
                "required": ["pattern", "example", "fix", "tip"],
            },
        },
        "vocabulary": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"word": {"type": "string"}, "meaning": {"type": "string"}},
                "required": ["word", "meaning"],
            },
        },
        "next_steps": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["summary", "strengths", "mistakes", "vocabulary", "next_steps"],
}


def helper_vars(L, native: str, settings: dict, char: dict | None = None) -> dict:
    """Values for the helper prompts above."""
    return {"where": f"{char['city']}, {char['country']}" if char else "a country where it's spoken","target": L.NAME, "target_upper": L.NAME.upper(), "native": native, "native_upper": native.upper(),
            "level": level_label(settings), **L.HINTS}


# ── Memory: what a character remembers between conversations ────────────────
# (each pack has MEMORY_SYSTEM in its own language; the schema is shared)

MEMORY_SCHEMA = {
    "type": "object",
    "properties": {
        "student_name": {"type": "string"},
        "about_student": {"type": "array", "items": {"type": "string"}},
        "told_student": {"type": "array", "items": {"type": "string"}},
        "relationship": {"type": "string"},
        "last_conversation": {"type": "string"},
        "follow_ups": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["student_name", "about_student", "told_student", "relationship",
                 "last_conversation", "follow_ups"],
}
