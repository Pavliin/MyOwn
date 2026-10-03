"""Deterministic reading of dates and times as people write them in mail.
French first, with English month/weekday names and am/pm as well.

Why this exists, with the evidence: the extraction model was asked for an
ISO timestamp and got it wrong in ways no prompt can fully prevent —
- a status mail with no date or time anywhere got "03/10 at 12:00" (today's
  date, noon), invented from nothing;
- a parcel notice that said "RETRAIT JUSQU'AU 05/10" got a due date of
  03/10, with an hour lifted from structured data elsewhere in the HTML;
- weekday and day numbers are exactly the kind of arithmetic LLMs fumble.
The project already moves this class of work out of the model and into code
(timezone conversion, past-date rejection). This is the same move for the
dates themselves: the model is asked to *point at* the passage of the mail
that states the date (a verbatim quote), and this module reads the date out
of that passage. A date that cannot be read from the mail's own words is not
a date to propose.

What it understands (all of these occur in the user's real mailbox):
    05/10          5/10/2026       05.10.26        2026-10-05
    18/09/2026 à 12h15             le 1er février 2027
    Samedi 24 octobre              mer. 7 oct. à 9h
    Lundi 26 octobre de 14h à 17h30
    Samedi 10 octobre | 8h–13h     du 24 au 26 octobre      du 30 octobre au 2 novembre
    14h  14 h 30  14:30  20h00-22h00  entre 12h et 13h  à midi  2:30 PM  10am
    demain à 14h   après-demain      October 5, 2026     5th of October
    2026-09-30T11:27:00+02:00

How the year is chosen when the text omits it: the first occurrence **on or
after `reference`**, and `reference` is the date the mail was *sent*, not
today — a mail from December that says "15 janvier" means next month, not
the January after the one we're in when it gets processed. When the text
also names a weekday ("Samedi 10 octobre"), the year must make that weekday
true (this year or next); if neither does, the moment is returned with
`weekday_ok=False` instead of silently picking a year — the caller decides
(extraction rejects it).

Known limits, stated rather than hidden:
- Numeric dates are day-first (French). "10/05" is 10 May; an American mail
  meaning 5 October cannot be told apart. Spelled-out months are unambiguous.
- A two-part numeric date like "4/5" (a rating, a fraction) *is* read as 4 May.
  This module is meant to be applied to the short quote the model points at,
  not blindly to a whole mail body.
- Weekday-only references ("lundi prochain"), "ce soir", durations ("1h30" read
  as a clock time is the caller's call) and Russian are not handled; anything
  not understood yields no moment rather than a guess.

Pure functions, no I/O: fully unit-tested offline (test_french_dates.py).
"""

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, time, timedelta

__all__ = ["Moment", "find_moments"]


@dataclass(frozen=True)
class Moment:
    day: date | None                 # None: only a time was found
    start_time: time | None = None
    end_time: time | None = None     # "8h–13h" -> start 08:00, end 13:00
    end_day: date | None = None      # "du 24 au 26 octobre"
    year_given: bool = False         # False: the year was inferred from `reference`
    weekday_ok: bool | None = None   # None: no weekday in the text; False: it contradicts the date
    relative: bool = False           # "demain", "today"
    span: tuple[int, int] = (0, 0)   # where in the input
    text: str = ""                   # the matched words


# ---------------------------------------------------------------------------
# vocabulary

def _fold(word: str) -> str:
    """Lowercase, accents removed: 'Février' -> 'fevrier'."""
    return "".join(c for c in unicodedata.normalize("NFD", word.lower()) if unicodedata.category(c) != "Mn")


_MONTHS = {
    1: "janvier janv january jan",
    2: "fevrier fevr fev february feb",
    3: "mars march mar",
    4: "avril avr april apr",
    5: "mai may",
    6: "juin june jun",
    7: "juillet juil july jul",
    8: "aout august aug",
    9: "septembre sept september sep",
    10: "octobre oct october",
    11: "novembre nov november",
    12: "decembre dec december",
}
_MONTH_NUM = {name: n for n, names in _MONTHS.items() for name in names.split()}

_WEEKDAYS = {
    0: "lundi lun monday mon",
    1: "mardi mar tuesday tues tue",
    2: "mercredi mer wednesday wed",
    3: "jeudi jeu thursday thurs thur thu",
    4: "vendredi ven friday fri",
    5: "samedi sam saturday sat",
    6: "dimanche dim sunday sun",
}
_WEEKDAY_NUM = {name: n for n, names in _WEEKDAYS.items() for name in names.split()}


def _alternation(words) -> str:
    """Regex alternation tolerant of accents, longest names first (so
    'septembre' wins over 'sept' wins over 'sep')."""
    accented = {"fevrier": "f[ée]vrier", "fevr": "f[ée]vr", "fev": "f[ée]v", "aout": "ao[uû]t", "decembre": "d[ée]cembre", "dec": "d[ée]c"}
    return "|".join(accented.get(w, w) for w in sorted(words, key=len, reverse=True))


_MON = _alternation(_MONTH_NUM)
_WDAY = _alternation(_WEEKDAY_NUM)
_ORD = r"(?:er|ère|ème|e|st|nd|rd|th)"
_END = r"(?![A-Za-zÀ-ÿ0-9])"

# ---------------------------------------------------------------------------
# date patterns (tried in this order; a later pattern never overlaps an earlier match)

_ISO = re.compile(
    r"(?<![\d])(?P<y>\d{4})-(?P<m>\d{2})-(?P<d>\d{2})"
    r"(?:[T ](?P<H>[01]\d|2[0-3]):(?P<M>[0-5]\d)(?::[0-5]\d)?(?:Z|[+-]\d{2}:?\d{2})?)?(?![\d])"
)
_RANGE_TEXT = re.compile(
    rf"(?<![\w])(?:du|from)\s+(?P<d1>[0-3]?\d){_ORD}?(?:\s+(?P<m1>{_MON})\.?)?\s+(?:au|to|jusqu['’]au)\s+"
    rf"(?P<d2>[0-3]?\d){_ORD}?\s+(?P<m2>{_MON})\.?(?:\s*,?\s*(?P<y>\d{{4}}))?{_END}",
    re.I,
)
_NUM3 = re.compile(
    r"(?<![\d/.\-])(?P<d>[0-3]?\d)(?P<sep>[/.\-])(?P<m>[01]?\d)(?P=sep)(?P<y>\d{4}|\d{2})(?![\d]|[/.\-]\d)"
)
_TEXT_DMY = re.compile(
    rf"(?<![\w])(?:(?P<wd>{_WDAY})\.?,?\s+)?(?:the\s+)?(?P<d>[0-3]?\d){_ORD}?\.?\s+(?:de\s+|of\s+)?(?P<mon>{_MON})\.?"
    rf"(?:\s*,?\s*(?P<y>\d{{4}}))?{_END}",
    re.I,
)
_TEXT_MDY = re.compile(
    rf"(?<![\w])(?:(?P<wd>{_WDAY})\.?,?\s+)?(?P<mon>{_MON})\.?\s+(?P<d>[0-3]?\d){_ORD}?(?![\d/])"
    rf"(?:,?\s+(?P<y>\d{{4}}))?{_END}",
    re.I,
)
_NUM2 = re.compile(r"(?<![\d/.\-])(?P<d>[0-3]?\d)/(?P<m>[01]?\d)(?![\d]|[/.\-]\d)")
_RELATIVE = re.compile(r"(?<![\w-])(?P<w>apr[eè]s-demain|aujourd['’]hui|demain|today|tomorrow)(?![\w-])", re.I)
_RELATIVE_DAYS = {"apres-demain": 2, "aujourd'hui": 0, "demain": 1, "today": 0, "tomorrow": 1}

# ---------------------------------------------------------------------------
# time patterns

_T_H = re.compile(r"(?<![\w:./])(?P<h>[01]?\d|2[0-3])\s?(?:h|H|heures?)\s?(?P<m>[0-5]\d)?(?![\w])")
_T_COLON = re.compile(r"(?<![\w:./])(?P<h>[01]?\d|2[0-3]):(?P<m>[0-5]\d)(?::[0-5]\d)?(?![\w:])")
_T_AMPM = re.compile(
    r"(?<![\w:./])(?P<h>1[0-2]|0?[1-9])(?::(?P<m>[0-5]\d))?\s?(?P<ap>[ap])\.?m\.?(?![\w])", re.I
)
_T_NOON = re.compile(r"(?:à|vers|de|jusqu['’]à|at)\s+(?P<w>midi|minuit|noon|midnight)(?![\w-])", re.I)
_RANGE_JOIN = re.compile(r"^\s*(?:[-–—]|à|jusqu['’]à|to|until)\s*$", re.I)


# ---------------------------------------------------------------------------
# helpers

def _safe_date(y: int, m: int, d: int) -> date | None:
    try:
        return date(y, m, d)
    except ValueError:
        return None


def _resolve(d: int, m: int, y: int | None, weekday: int | None, reference: date):
    """(date, year_given, weekday_ok) or None. See the module docstring for
    how a missing year is chosen."""
    if y is not None:
        found = _safe_date(y, m, d)
        if found is None:
            return None
        return found, True, (None if weekday is None else found.weekday() == weekday)

    candidates = [c for yy in range(reference.year, reference.year + 5)
                  if (c := _safe_date(yy, m, d)) is not None and c >= reference]
    if not candidates:
        return None
    if weekday is None:
        return candidates[0], False, None
    for c in candidates[:2]:                      # this year or next, not "some year in 2033"
        if c.weekday() == weekday:
            return c, False, True
    return candidates[0], False, False


def _overlaps(span: tuple[int, int], taken: list[tuple[int, int]]) -> bool:
    return any(span[0] < t1 and t0 < span[1] for t0, t1 in taken)


def _year(raw: str | None) -> int | None:
    if raw is None:
        return None
    return int(raw) + (2000 if len(raw) == 2 else 0)


def _wd(raw: str | None) -> int | None:
    return None if raw is None else _WEEKDAY_NUM.get(_fold(raw))


def _month(raw: str) -> int:
    return _MONTH_NUM[_fold(raw)]


def _clock(h: int, m: int | None) -> time:
    return time(h, m or 0)


# ---------------------------------------------------------------------------

def find_moments(text: str, reference: date, relative: bool = True) -> list[Moment]:
    """Every date/time the text states, in order of appearance.

    `reference`: the date the mail was sent (see the module docstring).
    `relative`: also read "demain", "aujourd'hui", "today"... relative to
    `reference`. Turn off when scanning a whole body, where "aujourd'hui" is
    usually just a word."""
    taken: list[tuple[int, int]] = []
    dates: list[Moment] = []

    def add(match, moment_kwargs):
        span = match.span()
        if _overlaps(span, taken):
            return
        taken.append(span)
        dates.append(Moment(span=span, text=match.group(0), **moment_kwargs))

    for m in _ISO.finditer(text):
        day = _safe_date(int(m["y"]), int(m["m"]), int(m["d"]))
        if day:
            clock = _clock(int(m["H"]), int(m["M"])) if m["H"] else None
            add(m, dict(day=day, start_time=clock, year_given=True))

    for m in _RANGE_TEXT.finditer(text):
        m2 = _month(m["m2"])
        m1 = _month(m["m1"]) if m["m1"] else m2
        y = _year(m["y"])
        start = _resolve(int(m["d1"]), m1, y, None, reference)
        if start is None:
            continue
        # "du 30 octobre au 2 novembre": the end belongs to the next month's occurrence.
        end = _resolve(int(m["d2"]), m2, y if y else start[0].year, None, reference)
        if end is None or end[0] < start[0]:
            end = _resolve(int(m["d2"]), m2, start[0].year + 1, None, reference)
        if end is not None:
            add(m, dict(day=start[0], end_day=end[0], year_given=start[1]))

    for m in _NUM3.finditer(text):
        day = _safe_date(_year(m["y"]), int(m["m"]), int(m["d"]))
        if day:
            add(m, dict(day=day, year_given=True))

    for rx in (_TEXT_DMY, _TEXT_MDY):
        for m in rx.finditer(text):
            resolved = _resolve(int(m["d"]), _month(m["mon"]), _year(m["y"]), _wd(m["wd"]), reference)
            if resolved:
                add(m, dict(day=resolved[0], year_given=resolved[1], weekday_ok=resolved[2]))

    for m in _NUM2.finditer(text):
        resolved = _resolve(int(m["d"]), int(m["m"]), None, None, reference)
        if resolved and 1 <= int(m["m"]) <= 12:
            add(m, dict(day=resolved[0], year_given=False))

    if relative:
        for m in _RELATIVE.finditer(text):
            key = _fold(m["w"]).replace("’", "'")
            add(m, dict(day=reference + timedelta(days=_RELATIVE_DAYS[key]), relative=True))

    # ---- times -----------------------------------------------------------
    times: list[tuple[tuple[int, int], time]] = []

    def add_time(match, clock, group="h"):
        span = match.span()
        if _overlaps(span, taken) or any(span[0] < t1 and t0 < span[1] for (t0, t1), _ in times):
            return
        times.append((span, clock))

    for m in _T_NOON.finditer(text):
        add_time(m, time(12, 0) if m["w"].lower() in ("midi", "noon") else time(0, 0))
    for m in _T_AMPM.finditer(text):
        hour = int(m["h"]) % 12 + (12 if m["ap"].lower() == "p" else 0)
        add_time(m, time(hour, int(m["m"] or 0)))
    for m in _T_COLON.finditer(text):
        add_time(m, _clock(int(m["h"]), int(m["m"])))
    for m in _T_H.finditer(text):
        add_time(m, _clock(int(m["h"]), int(m["m"]) if m["m"] else 0))
    times.sort(key=lambda t: t[0][0])

    # "14h à 17h30", "8h–13h": two clock times joined by a dash or "à" are one range.
    merged: list[tuple[tuple[int, int], time, time | None]] = []
    i = 0
    while i < len(times):
        (s0, e0), t0 = times[i]
        if i + 1 < len(times):
            (s1, e1), t1 = times[i + 1]
            between = re.search(r"\bentre\s*$", text[max(0, s0 - 8):s0], re.I) and re.fullmatch(r"\s+(?:et|and)\s+", text[e0:s1])
            if _RANGE_JOIN.match(text[e0:s1]) or between:
                merged.append(((s0, e1), t0, t1))
                i += 2
                continue
        merged.append(((s0, e0), t0, None))
        i += 1

    # ---- pair each date with the nearest time on the same line ----------------
    used: set[int] = set()
    out: list[Moment] = []
    for d in sorted(dates, key=lambda x: x.span[0]):
        pick = None
        for idx, ((s, e), t0, t1) in enumerate(merged):
            if idx in used:
                continue
            if s >= d.span[1] and s - d.span[1] <= 40 and "\n" not in text[d.span[1]:s]:
                pick = idx
                break
            if e <= d.span[0] and d.span[0] - e <= 40 and "\n" not in text[e:d.span[0]]:
                pick = idx
        if pick is None or d.start_time is not None:
            out.append(d)
            continue
        used.add(pick)
        (s, e), t0, t1 = merged[pick]
        lo, hi = min(d.span[0], s), max(d.span[1], e)
        out.append(Moment(
            day=d.day, start_time=t0, end_time=t1, end_day=d.end_day, year_given=d.year_given,
            weekday_ok=d.weekday_ok, relative=d.relative, span=(lo, hi), text=text[lo:hi],
        ))
    for idx, ((s, e), t0, t1) in enumerate(merged):
        if idx not in used:
            out.append(Moment(day=None, start_time=t0, end_time=t1, span=(s, e), text=text[s:e]))
    return sorted(out, key=lambda x: x.span[0])
