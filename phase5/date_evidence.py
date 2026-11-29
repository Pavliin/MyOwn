"""Checking the model's dates against the mail's own words.

Measured on the user's real mailbox (23 mails, labelled by hand), the
extraction model invents dates and hours that appear nowhere in the mail:
- a status mail with no date got a due date equal to the day it was sent;
- a newsletter got "31 December 23:59:59";
- a parcel notice that gave a day but no hour got an hour of "17:00", a
  catalogue's first activity got "00:00".
Asking the model to be more careful does not fix this class of error, so the
model is asked to *quote* the passage of the mail that states the date
(`evidence`, copied word for word), and this module decides:

1. the quote must literally appear in the mail (else the date is dropped);
2. the date is read out of the quote by `french_dates` — the model's own ISO
   date is only used to choose between several dates inside one quote;
3. a clock time is accepted only if the quote states it, or if the model's
   time is one that appears somewhere in the mail's text;
4. an event needs a date AND a time that survived 1–3, otherwise it is not
   an event (a date alone is not an appointment); a reminder keeps existing
   without them, but never with a made-up due date.

A day-only reminder gets an end-of-day due time and `due_date_only=True`, so
that nothing downstream mistakes the placeholder hour for information.

Pure functions, offline-tested (test_date_evidence.py).
"""

import re
from datetime import date, datetime, time, timedelta
from email.utils import parsedate_to_datetime

from french_dates import Moment, find_moments

END_OF_DAY = time(23, 59, 59)
_DEFAULT_LOCAL_FMT = "%Y-%m-%dT%H:%M:%S"


def parse_mail_date(header: str | None) -> date | None:
    """Date of an RFC-2822 `Date:` header, in the sender's own offset (the
    day the sender saw), or None when absent/unreadable."""
    if not header:
        return None
    try:
        return parsedate_to_datetime(header).date()
    except (TypeError, ValueError):
        return None


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'").replace("‘", "'")).strip().casefold()


def quote_in_body(quote: str | None, body: str) -> bool:
    return bool(quote and quote.strip()) and _norm(quote) in _norm(body)


def _local(day: date, clock: time) -> str:
    return datetime.combine(day, clock).strftime(_DEFAULT_LOCAL_FMT)


def _claimed_day(claimed_local: str | None) -> date | None:
    try:
        return datetime.strptime(claimed_local[:10], "%Y-%m-%d").date() if claimed_local else None
    except ValueError:
        return None


def _claimed_time(claimed_local: str | None) -> time | None:
    try:
        return datetime.strptime(claimed_local, _DEFAULT_LOCAL_FMT).time() if claimed_local else None
    except ValueError:
        return None


def resolve(evidence: str | None, claimed_local: str | None, body: str, reference: date):
    """(moment, reason). `moment` is the quote's date read by french_dates, or
    None with the reason it could not be trusted."""
    if not evidence or not evidence.strip():
        return None, "pas de citation"
    if not quote_in_body(evidence, body):
        return None, "citation absente du mail"
    moments = [m for m in find_moments(evidence, reference) if m.day is not None]
    if not moments:
        return None, "aucune date lisible dans la citation"
    sane = [m for m in moments if m.weekday_ok is not False]
    if not sane:
        return None, "jour de la semaine incohérent avec la date"
    claimed = _claimed_day(claimed_local)
    for m in sane:
        if claimed is not None and m.day == claimed:
            return m, "ok"
    if len(sane) == 1:
        return sane[0], "ok"
    return None, "plusieurs dates dans la citation"


def _times_in_body(body: str, reference: date) -> set[time]:
    found: set[time] = set()
    for m in find_moments(body, reference, relative=False):
        for t in (m.start_time, m.end_time):
            if t is not None:
                found.add(t)
    return found


def _pick_time(moment: Moment, claimed_local: str | None, body_times: set[time]) -> time | None:
    if moment.start_time is not None:
        return moment.start_time
    claimed = _claimed_time(claimed_local)
    if claimed is not None and claimed in body_times:
        return claimed
    return None


def verify_dates(extracted: dict, body: str, mail_date: date) -> dict:
    """Rewrites `event` / `reminder` dates from verified evidence, drops what
    cannot be verified, and records why in `extracted["date_checks"]`."""
    checks: list[str] = []
    body_times = _times_in_body(body, mail_date)

    event = extracted.get("event")
    if event:
        moment, reason = resolve(event.get("evidence"), event.get("start_local"), body, mail_date)
        clock = _pick_time(moment, event.get("start_local"), body_times) if moment else None
        if moment is None or clock is None:
            checks.append(f"événement écarté : {reason if moment is None else 'heure absente du mail'}")
            extracted["has_event"] = False
            extracted["event"] = None
        else:
            event["start_local"] = _local(moment.day, clock)
            end_clock = moment.end_time
            if end_clock is None:
                claimed_end = _claimed_time(event.get("end_local"))
                same_day = _claimed_day(event.get("end_local")) == moment.day
                end_clock = claimed_end if (claimed_end in body_times and same_day) else None
            event["end_local"] = _local(moment.day, end_clock) if end_clock and end_clock > clock else None
            checks.append("événement : date lue dans la citation")

    reminder = extracted.get("reminder")
    if reminder:
        if reminder.get("due_local"):
            moment, reason = resolve(reminder.get("evidence"), reminder["due_local"], body, mail_date)
            if moment is None:
                checks.append(f"échéance de la tâche retirée : {reason}")
                reminder["due_local"] = None
            else:
                clock = _pick_time(moment, reminder["due_local"], body_times)
                reminder["due_local"] = _local(moment.end_day or moment.day, clock or END_OF_DAY)
                reminder["due_date_only"] = clock is None
                checks.append("tâche : échéance lue dans la citation")
        else:
            reminder["due_local"] = None

    extracted["date_checks"] = checks
    return extracted
