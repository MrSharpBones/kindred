"""The real-world 'now' for each character: their local date and time, the
season where they live, and festivities that are on or coming up.

The logic lives here; the words come from the character's language pack
(langs/<code>.py): now_sentence(), SEASONS, COMMON_FIESTAS, fiesta_on(),
fiesta_coming() and NOW_NOTE."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


def part_of_day(h: int) -> str:
    """'night', 'morning', 'midday', 'afternoon', 'dusk' (18–21) or 'evening'
    (packs translate it)."""
    if h < 6:
        return "night"
    if h < 12:
        return "morning"
    if h < 15:
        return "midday"
    if h < 18:
        return "afternoon"
    if h < 21:
        return "dusk"
    return "evening"


def season_key(climate: str, month: int) -> str:
    """The season where the character lives. Four seasons for temperate climates
    (flipped in the south); local seasons for the tropics and Mexico City."""
    if climate in ("north", "south", "mediterranean", "quebec"):
        m = month if climate != "south" else (month + 5) % 12 + 1  # flip the hemisphere
        if m in (12, 1, 2):
            return "winter"
        if m in (3, 4, 5):
            return "spring"
        if m in (6, 7, 8):
            return "summer"
        return "autumn"
    if climate == "cdmx":
        if month in (11, 12, 1, 2):
            return "cool"
        if month in (3, 4, 5):
            return "dry"
        return "rainy"
    if climate in ("medellin", "bogota"):
        return "rainy" if month in (4, 5, 10, 11) else "mild"
    if climate == "caribbean":
        return "hurricane" if month in (6, 7, 8, 9, 10, 11) else "mild"
    return "mild"


def season_text(pack, climate: str, key: str) -> str:
    """A pack's description: SEASONS["climate:key"], else SEASONS["key"]."""
    seasons = getattr(pack, "SEASONS", {})
    return seasons.get(f"{climate}:{key}") or seasons.get(key, "")


# ── Moveable feasts, for character "fiestas" lists ───────────────────────────

def easter(year: int) -> date:
    """Gregorian Easter Sunday (anonymous algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return date(year, month, day)


def nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    """The n-th given weekday (0 = Monday) of a month; n = -1 for the last one."""
    if n > 0:
        first = date(year, month, 1)
        return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))
    last = (date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1))
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def holy_week(year: int) -> tuple[date, date]:
    e = easter(year)
    return e - timedelta(days=7), e


def feria_de_abril(year: int) -> tuple[date, date]:
    e = easter(year)  # Seville's fair starts about two weeks after Easter
    return e + timedelta(days=13), e + timedelta(days=20)


def shrove_tuesday(year: int) -> tuple[date, date]:
    d = easter(year) - timedelta(days=47)  # Pancake Day / Mardi gras
    return d, d


def carnaval_de_binche(year: int) -> tuple[date, date]:
    e = easter(year)  # the three days before Ash Wednesday
    return e - timedelta(days=49), e - timedelta(days=47)


def thanksgiving_us(year: int) -> tuple[date, date]:
    d = nth_weekday(year, 11, 3, 4)  # fourth Thursday of November
    return d, d + timedelta(days=3)


def action_de_grace(year: int) -> tuple[date, date]:
    d = nth_weekday(year, 10, 0, 2)  # Canadian Thanksgiving: second Monday of October
    return d - timedelta(days=2), d


def beaujolais_nouveau(year: int) -> tuple[date, date]:
    d = nth_weekday(year, 11, 3, 3)  # third Thursday of November
    return d, d


def notting_hill_carnival(year: int) -> tuple[date, date]:
    d = nth_weekday(year, 8, 0, -1)  # August bank holiday weekend
    return d - timedelta(days=1), d


def temps_des_sucres(year: int) -> tuple[date, date]:
    return date(year, 3, 1), date(year, 4, 20)


# ── Festivities on now or coming up ──────────────────────────────────────────

def _span(spec, year: int) -> tuple[date, date]:
    start, end, _ = spec
    if callable(start):  # moveable feast: start(year) -> (first day, last day)
        return start(year)
    s = date(year, *map(int, start.split("-")))
    e = date(year, *map(int, end.split("-")))
    if e < s:  # wraps the new year
        e = date(year + 1, e.month, e.day)
    return s, e


def fiestas_now(pack, specs: list, today: date) -> list[str]:
    out = []
    for spec in list(getattr(pack, "COMMON_FIESTAS", [])) + specs:
        name = spec[2]
        for year in (today.year - 1, today.year):
            s, e = _span(spec, year)
            if s <= today <= e:
                out.append(pack.fiesta_on(name))
                break
            s2, _ = _span(spec, year + 1)
            for start in (s, s2):
                if timedelta(0) < start - today <= timedelta(days=10):
                    out.append(pack.fiesta_coming(name, (start - today).days))
                    break
            else:
                continue
            break
    return list(dict.fromkeys(out))  # dedupe, keep order


def now_for(char: dict, pack, at: datetime | None = None) -> tuple[str, str]:
    """(text for the system prompt, season key) for this character, right now."""
    tz = ZoneInfo(char.get("tz", "UTC"))
    now = (at or datetime.now(tz)).astimezone(tz)
    climate = char.get("climate", "")
    key = season_key(climate, now.month)
    lines = [pack.now_sentence(char["city"], now, part_of_day(now.hour))]
    if desc := season_text(pack, climate, key):
        lines.append(pack.season_sentence(char["city"], desc))
    lines += fiestas_now(pack, char.get("fiestas", []), now.date())
    lines.append(pack.NOW_NOTE)
    return " ".join(lines), key
