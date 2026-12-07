"""Zeit-Hilfsfunktionen.

Grundsätze:
- Zeitpunkte werden als ISO-8601-Text mit UTC-Abstand gespeichert,
  z. B. "2026-11-27T08:02:11+01:00". So bleiben sie auch nach einer
  Zeitumstellung eindeutig.
- Dauern werden immer aus Start und Ende berechnet, nie hochgezählt.
  Das übersteht Ruhezustand, Mitternacht und Zeitumstellung.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta

MIN_YEAR = 2000
MAX_YEAR = 2100

# Ein Zeitpunkt braucht Datum und Uhrzeit. Ein blosses Datum wäre stillschweigend Mitternacht.
_TIME_SHAPE = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}")


class Clock:
    """Liefert die aktuelle Zeit. In Tests wird sie durch eine Attrappe ersetzt."""

    def now(self) -> datetime:
        return datetime.now().astimezone().replace(microsecond=0)


def to_iso(moment: datetime) -> str:
    """Zeitpunkt als Text mit UTC-Abstand, auf Sekunden genau."""
    return moment.replace(microsecond=0).isoformat(timespec="seconds")


def parse_iso(text: str) -> datetime:
    """Liest einen Zeitpunkt.

    Erlaubt sind "2026-11-27T08:02", "2026-11-27T08:02:11" und dieselben
    Formen mit UTC-Abstand. Ohne UTC-Abstand gilt die lokale Zeit dieses
    Computers.
    """
    if not isinstance(text, str):
        raise ValueError("Zeitpunkt muss Text sein")
    raw = text.strip()
    if not _TIME_SHAPE.match(raw):
        raise ValueError("Zeitpunkt braucht die Form JJJJ-MM-TTThh:mm")
    if raw.endswith(("Z", "z")):
        raw = raw[:-1] + "+00:00"
    moment = datetime.fromisoformat(raw)
    if not MIN_YEAR <= moment.year <= MAX_YEAR:
        raise ValueError("Jahr ausserhalb des erlaubten Bereichs")
    if moment.tzinfo is None:
        moment = moment.astimezone()
    return moment.replace(microsecond=0)


def parse_date(text: str) -> date:
    """Liest ein Datum der Form JJJJ-MM-TT."""
    if not isinstance(text, str):
        raise ValueError("Datum muss Text sein")
    day = date.fromisoformat(text.strip())
    if not MIN_YEAR <= day.year <= MAX_YEAR:
        raise ValueError("Jahr ausserhalb des erlaubten Bereichs")
    return day


def local_date(moment: datetime) -> date:
    """Das Kalenderdatum eines Zeitpunkts in der lokalen Zeit dieses Computers."""
    return moment.astimezone().date()


def day_start(day: date) -> datetime:
    """Lokale Mitternacht zu Beginn eines Tages, mit dem dann gültigen UTC-Abstand."""
    return datetime(day.year, day.month, day.day).astimezone()


def day_bounds(day: date) -> tuple[datetime, datetime]:
    """Beginn und Ende (ausschliesslich) eines lokalen Kalendertages."""
    return day_start(day), day_start(day + timedelta(days=1))


def month_key(day: date) -> str:
    """Schlüssel der Monatsdatei, z. B. "2026-11"."""
    return f"{day.year:04d}-{day.month:02d}"


def iter_days(first: date, last: date):
    """Alle Tage von first bis last, beide eingeschlossen."""
    day = first
    while day <= last:
        yield day
        day += timedelta(days=1)


def overlap_seconds(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> int:
    """Wie viele Sekunden sich zwei Zeitspannen überschneiden."""
    start = max(a_start, b_start)
    end = min(a_end, b_end)
    return max(0, int((end - start).total_seconds()))


def format_hms(seconds: float) -> str:
    """Dauer als h:mm:ss, z. B. 1:05:09."""
    total = max(0, int(seconds))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}"


def format_hm(seconds: float) -> str:
    """Dauer als h:mm, auf die Minute abgerundet, z. B. 1:05."""
    total = max(0, int(seconds))
    hours, rest = divmod(total, 3600)
    return f"{hours}:{rest // 60:02d}"
