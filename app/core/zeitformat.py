"""Age of a point in time in days/weeks/months instead of as a date
(E-94).

Peter: easier to perceive than a date that first has to be "translated"
(how long ago is that?) - important for the roll list per sort, to use
up older rolls first (E-92) and to see how long a roll has already been
in use.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone, tzinfo
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.core.sprache import t, tn


def _zone() -> tzinfo | None:
    """The time zone for showing times (O-85, E-284): that of the server.
    TZ names it where it is set (the Docker image presets Europe/Berlin);
    otherwise - or if the name is unknown - None, which means the local
    time of the computer the app runs on (Windows installation)."""
    name = os.environ.get("TZ", "").strip()
    if not name:
        return None
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return None


ZONE = _zone()


def ortszeit(zeitpunkt: datetime) -> datetime:
    """Every point in time is stored as UTC without a zone
    (datetime.utcnow); for showing it, turn it into local time."""
    if zeitpunkt.tzinfo is None:
        zeitpunkt = zeitpunkt.replace(tzinfo=timezone.utc)
    return zeitpunkt.astimezone(ZONE)


def alter_text(zeitpunkt: datetime) -> str:
    """Rough, rounded age - not an exact date (that is also given in the
    title attribute, see templates)."""
    tage = (datetime.utcnow() - zeitpunkt).days
    if tage < 1:
        return t("zeit.heute")
    if tage < 14:
        return tn("zeit.tage", tage)
    wochen = tage // 7
    if wochen < 9:
        return tn("zeit.wochen", wochen)
    return tn("zeit.monate", round(tage / 30.44))


def datum_text(zeitpunkt: datetime) -> str:
    """A date as it is written in the language of the page."""
    return ortszeit(zeitpunkt).strftime(t("zeit.format_datum"))


def datum_zeit_text(zeitpunkt: datetime) -> str:
    """Date and time as written in the language of the page."""
    return ortszeit(zeitpunkt).strftime(t("zeit.format_datum_zeit"))
