"""Everyone you can talk to, from all the language packs (langs/<code>.py,
where each person's profile, voice and daily life are written)."""

import langs

CHARACTERS = {}
for _code, _pack in langs.PACKS.items():
    for _cid, _c in _pack.CHARACTERS.items():
        assert _cid not in CHARACTERS, f"two people with the id {_cid!r}"
        CHARACTERS[_cid] = {**_c, "lang": _code}

DEFAULT_CHARACTER = langs.get(langs.DEFAULT).DEFAULT_CHARACTER


def get(cid: str | None) -> dict:
    return CHARACTERS.get(cid or "") or CHARACTERS[DEFAULT_CHARACTER]


def pack(char: dict):
    """The language pack this person speaks."""
    return langs.get(char.get("lang"))


def moments_for(char: dict, season_key: str) -> list[str]:
    """The character's 'hoy' moments that fit the current season."""
    out = []
    for m in char.get("hoy", []):
        if isinstance(m, str):
            out.append(m)
        elif season_key in m.get("when", []):
            out.append(m["t"])
    return out


def public_list() -> list[dict]:
    keys = ("name", "short", "age", "city", "country", "voice", "color", "tagline", "lang")
    return [{"id": cid, **{k: c[k] for k in keys}, "pitch": c.get("pitch", "+0Hz"), "pace": c.get("pace", 0)}
            for cid, c in CHARACTERS.items()]
