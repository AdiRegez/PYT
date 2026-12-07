"""Gemeinsame Hilfen für die Tests."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

# Feste Zeitzone, damit die Tests überall dasselbe Ergebnis liefern.
# Windows kennt tzset nicht; dort gilt die Zeitzone des Computers.
if hasattr(time, "tzset"):
    os.environ["TZ"] = os.environ.get("PYT_TEST_TZ", "Europe/Zurich")
    time.tzset()

from pyt.core import Tracker  # noqa: E402
from pyt.storage import Store  # noqa: E402
from pyt.timeutil import to_iso  # noqa: E402


def _offset_hours(year: int, month: int, day: int) -> float:
    return datetime(year, month, day, 12).astimezone().utcoffset().total_seconds() / 3600


# Tests zur Zeitumstellung brauchen die mitteleuropäischen Regeln (Winter +1, Sommer +2).
CENTRAL_EUROPE = _offset_hours(2026, 1, 15) == 1 and _offset_hours(2026, 7, 15) == 2

needs_central_europe = unittest.skipUnless(
    CENTRAL_EUROPE, "braucht mitteleuropäische Zeit (Zeitumstellung Ende März und Ende Oktober)"
)


def at(text: str) -> str:
    """Lokale Zeit "2026-11-27T08:00:00" als gespeicherter Text mit UTC-Abstand."""
    return to_iso(datetime.fromisoformat(text).astimezone())


class FakeClock:
    """Eine Uhr, die nur läuft, wenn der Test es sagt."""

    def __init__(self, text: str):
        self.current = datetime.fromisoformat(text).astimezone()

    def now(self) -> datetime:
        return self.current

    def set(self, text: str) -> None:
        self.current = datetime.fromisoformat(text).astimezone()

    def advance(self, **delta) -> None:
        # astimezone() setzt nach einer Zeitumstellung den dann gültigen UTC-Abstand.
        self.current = (self.current + timedelta(**delta)).astimezone()


class TrackerCase(unittest.TestCase):
    """Legt für jeden Test einen leeren Datenordner und eine Zeiterfassung mit Test-Uhr an."""

    START = "2026-11-27T08:00:00"

    def setUp(self):
        self.data_dir = Path(tempfile.mkdtemp(prefix="pyt-test-"))
        self.addCleanup(shutil.rmtree, self.data_dir, ignore_errors=True)
        self.clock = FakeClock(self.START)
        self.store = Store(self.data_dir)
        self.tracker = Tracker(self.store, self.clock)

    def reopen(self) -> Tracker:
        """Simuliert einen Neustart des Programms mit denselben Daten."""
        self.store = Store(self.data_dir)
        self.tracker = Tracker(self.store, self.clock)
        return self.tracker

    def work(self, minutes: int) -> None:
        """Lässt die Uhr laufen und sendet dabei jede Minute ein Lebenszeichen, wie im echten Betrieb."""
        for _ in range(minutes):
            self.clock.advance(minutes=1)
            self.tracker.heartbeat()

    def all_entries(self) -> list:
        entries = []
        for key in self.store.month_keys():
            entries.extend(self.store.load_month(key))
        return entries

    def spans(self) -> list:
        """Start und Ende aller gespeicherten Abschnitte als "hh:mm", sortiert."""
        return sorted((e["start"][11:16], e["end"][11:16]) for e in self.all_entries())
