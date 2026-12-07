"""Kern der Zeiterfassung.

Es gibt eine einzige Uhr: Arbeitszeit besteht aus Abschnitten mit Start, Ende,
optionalem Projekt und optionalem Kommentar. Es läuft höchstens ein Abschnitt.
"Allgemein" ist ein Abschnitt ohne Projekt. Die Tagesarbeitszeit ist die Summe
aller Abschnitte.

Projekte können einem Arbeitgeber zugeschrieben sein; ein Arbeitgeber hat ein
Tagessoll. Die Zeit zwischen Aus- und Einstempeln am selben Tag ist eine Pause
mit einer Art (Kaffee, Essen, ...).

Dieses Modul weiss nichts von Fenstern, Browsern oder Windows. Es arbeitet nur
mit dem Datenspeicher und einer Uhr und lässt sich deshalb automatisch testen.
"""

from __future__ import annotations

import logging
import re
import secrets
import threading
import unicodedata
from datetime import date, datetime, timedelta

from .storage import Store
from .timeutil import (
    Clock,
    day_bounds,
    day_start,
    iter_days,
    local_date,
    month_key,
    overlap_seconds,
    parse_iso,
    to_iso,
)

log = logging.getLogger("pyt.core")

MAX_COMMENT = 2000
MAX_NAME = 60
MAX_ENTRY_SECONDS = 24 * 3600
MAX_RANGE_DAYS = 366
MAX_SEARCH_TEXT = 200
SEARCH_LIMIT = 200

# Bleibt das Lebenszeichen länger aus, war der Computer im Ruhezustand.
GAP_SECONDS = 180

# Eine Endzeit darf so viele Sekunden in der Zukunft liegen (Eingabe auf die Minute genau).
FUTURE_TOLERANCE = 60

# So weit zurück wird nach Abschnitten gesucht, die in einen Zeitraum hineinragen.
LOOKBACK_DAYS = 7

# Arten von Pausen. «other» gilt, wenn beim Ausstempeln nichts gewählt wurde (z. B. mit dem Pedal).
PAUSE_KINDS = ("smoke", "toilet", "meal", "phone", "coffee", "other")

# Kürzere Unterbrüche gelten nicht als Pause (z. B. versehentlich aus- und gleich wieder eingestempelt).
MIN_PAUSE_SECONDS = 60

MAX_TARGET_MINUTES = 24 * 60
PAUSE_LIST_LIMIT = 300

_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

# Vorgabefarben für neue Projekte, in fester Reihenfolge: Blau, Orange, Türkis,
# Gelb, Rosa, Grün, Violett, Rot. Die Reihenfolge ist rechnerisch darauf geprüft,
# dass benachbarte Farben auch bei Rot-Grün-Sehschwäche unterscheidbar bleiben.
# Dieselbe Liste steht in web/js/store.js (dort mit den Stufen für die dunkle Darstellung).
PALETTE = [
    "#257de0",
    "#f47230",
    "#00b894",
    "#f2a600",
    "#ee7fac",
    "#008a17",
    "#6a4ce2",
    "#ec4647",
]


class TrackerError(Exception):
    """Eine Eingabe oder Aktion ist nicht zulässig.

    code   – Kennung, zu der die Sprachdatei den Meldungstext liefert
    status – passender HTTP-Status für die Schnittstelle
    params – Werte, die in den Meldungstext eingesetzt werden
    """

    def __init__(self, code: str, status: int = 400, **params):
        super().__init__(code)
        self.code = code
        self.status = status
        self.params = params


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(5)}"


def _span(entry: dict):
    """Start und Ende eines gespeicherten Abschnitts, oder None, wenn er unbrauchbar ist."""
    try:
        start = parse_iso(entry["start"])
        end = parse_iso(entry["end"])
    except (KeyError, ValueError, TypeError):
        return None
    if end <= start:
        return None
    return start, end


def _sort_key(entry: dict) -> float:
    span = _span(entry)
    return span[0].timestamp() if span else float("inf")


def _try_parse(text):
    try:
        return parse_iso(text)
    except (ValueError, TypeError):
        return None


def fold(text: str) -> str:
    """Vereinfacht Text für die Suche: Gross- und Kleinschreibung, Umlaute und Akzente zählen nicht.

    «Prüfung» und «prufung» gelten damit als gleich, «Strasse» und «Straße» ebenfalls.
    """
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


class Tracker:
    """Die Zeiterfassung. Alle öffentlichen Methoden sind gegen gleichzeitige Aufrufe gesichert."""

    def __init__(self, store: Store, clock: Clock | None = None):
        self.store = store
        self.clock = clock or Clock()
        self.lock = threading.RLock()
        # Zähler, der bei jeder Datenänderung steigt. Die Oberfläche lädt nur neu, wenn er sich ändert.
        self.rev = 1
        # Kennung dieses Programmlaufs. Nach einem Neustart beginnt der Zähler wieder bei 1;
        # an der neuen Kennung erkennt die Oberfläche, dass das kein veralteter Stand ist.
        self.session = secrets.token_hex(4)
        self._listeners: list = []

    # ------------------------------------------------------------------
    # Hilfen
    # ------------------------------------------------------------------

    def add_listener(self, callback) -> None:
        """callback(ereignis, daten) wird nach Start, Stopp und ähnlichen Ereignissen aufgerufen."""
        self._listeners.append(callback)

    def _emit(self, event: str, **payload) -> None:
        for callback in list(self._listeners):
            try:
                callback(event, payload)
            except Exception:  # Ein fehlerhafter Zuhörer darf die Zeiterfassung nicht stören.
                log.exception("Fehler in einem Ereignis-Empfänger")

    def _now(self) -> datetime:
        return self.clock.now()

    def _bump(self) -> None:
        self.rev += 1

    def _min_seconds(self) -> int:
        return self.store.load_config()["min_entry_seconds"]

    def _project_map(self) -> dict:
        return {p["id"]: p for p in self.store.load_projects()}

    def _check_project(self, project_id, for_start: bool = False):
        if project_id is None:
            return None
        project = self._project_map().get(project_id) if isinstance(project_id, str) else None
        if project is None:
            raise TrackerError("project_not_found", 404)
        if for_start and project.get("archived"):
            raise TrackerError("project_archived", 409, name=project["name"])
        return project

    @staticmethod
    def _clean_comment(value) -> str:
        if value is None:
            return ""
        if not isinstance(value, str):
            raise TrackerError("invalid_input")
        text = value.replace("\r\n", "\n").replace("\r", "\n").strip()
        if len(text) > MAX_COMMENT:
            raise TrackerError("comment_too_long", max=MAX_COMMENT)
        return text

    @staticmethod
    def _parse_time(value) -> datetime:
        try:
            return parse_iso(value)
        except (ValueError, TypeError):
            raise TrackerError("invalid_time") from None

    def _month_keys_for(self, start: datetime, end: datetime) -> list:
        first = local_date(start - timedelta(days=LOOKBACK_DAYS))
        last = local_date(end)
        keys = []
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            keys.append(f"{year:04d}-{month:02d}")
            month += 1
            if month > 12:
                year, month = year + 1, 1
        return keys

    def _entries_between(self, start: datetime, end: datetime) -> list:
        """Gespeicherte Abschnitte, die die Zeitspanne [start, end) berühren, nach Start sortiert."""
        found = []
        existing = set(self.store.month_keys())
        for key in self._month_keys_for(start, end):
            if key not in existing:
                continue
            for entry in self.store.load_month(key):
                span = _span(entry)
                if span is None:
                    log.debug("Unbrauchbarer Abschnitt %s in %s übersprungen", entry.get("id"), key)
                    continue
                if span[0] < end and start < span[1]:
                    found.append((entry, span[0], span[1]))
        found.sort(key=lambda item: item[1])
        return found

    def _find_entry(self, entry_id: str):
        """Sucht einen Abschnitt in allen Monatsdateien. Gibt (Monat, Liste, Index) zurück."""
        if isinstance(entry_id, str):
            for key in reversed(self.store.month_keys()):
                entries = self.store.load_month(key)
                for index, entry in enumerate(entries):
                    if entry.get("id") == entry_id:
                        return key, entries, index
        raise TrackerError("entry_not_found", 404)

    def _save_entry(self, entry: dict, old_key: str | None = None) -> None:
        """Speichert einen Abschnitt in der Monatsdatei seines Starttages."""
        key = month_key(local_date(parse_iso(entry["start"])))
        if old_key and old_key != key:
            remaining = [e for e in self.store.load_month(old_key) if e.get("id") != entry["id"]]
            self.store.save_month(old_key, remaining)
        entries = [e for e in self.store.load_month(key) if e.get("id") != entry["id"]]
        entries.append(entry)
        entries.sort(key=_sort_key)
        self.store.save_month(key, entries)

    def _stored_copy(self, entry: dict):
        key = month_key(local_date(parse_iso(entry["start"])))
        if key not in self.store.month_keys():
            return None
        for existing in self.store.load_month(key):
            if existing.get("id") == entry["id"]:
                return existing
        return None

    def _finish_running(self, state: dict, end: datetime, protect_existing: bool = False):
        """Schliesst den laufenden Abschnitt ab. Gibt den gespeicherten Abschnitt zurück oder None.

        Sehr kurze Abschnitte (versehentlicher Doppeldruck) werden verworfen.
        """
        running = state["running"]
        state["running"] = None
        start = _try_parse(running.get("start"))
        if start is None:
            log.error("Laufender Abschnitt ohne gültigen Start verworfen: %r", running)
            return None
        if end < start:
            end = start
        seconds = (end - start).total_seconds()
        if seconds <= 0 or seconds < self._min_seconds():
            return None
        entry = {
            "id": running["id"],
            "start": to_iso(start),
            "end": to_iso(end),
            "project": running.get("project"),
            "comment": running.get("comment") or "",
            "source": running.get("source") or "ui",
        }
        if running.get("edited"):
            entry["edited"] = running["edited"]
        if protect_existing:
            existing = self._stored_copy(entry)
            if existing is not None:
                return existing
        self._save_entry(entry)
        return entry

    def _valid_last_project(self, state: dict):
        project_id = state.get("last_project")
        if project_id is None:
            return None
        project = self._project_map().get(project_id) if isinstance(project_id, str) else None
        if project is None or project.get("archived"):
            return None
        return project_id

    # ------------------------------------------------------------------
    # Stempeln
    # ------------------------------------------------------------------

    def start(self, project_id=None, source: str = "ui") -> dict:
        """Stempelt ein. Läuft schon ein Abschnitt auf einem anderen Projekt, wird gewechselt."""
        with self.lock:
            self._check_project(project_id, for_start=True)
            now = self._now()
            state = self.store.load_state()
            running = state.get("running")
            switched = False
            if running:
                if running.get("project") == project_id:
                    return self.status()
                self._finish_running(state, now)
                switched = True
            else:
                self._close_pause(state, now)
            state["running"] = {
                "id": new_id("e"),
                "start": to_iso(now),
                "project": project_id,
                "comment": "",
                "source": source,
            }
            state["last_project"] = project_id
            state["heartbeat"] = to_iso(now)
            self.store.save_state(state)
            self._bump()
            self._emit("started", project=project_id, switched=switched, source=source, at=to_iso(now))
            return self.status()

    def stop(self, source: str = "ui", pause: str | None = None) -> dict:
        """Stempelt aus. Ohne laufenden Abschnitt passiert nichts.

        pause nennt die Art der Pause, die jetzt beginnt (siehe PAUSE_KINDS). Ohne Angabe
        gilt «other». Beim nächsten Einstempeln am selben Tag wird die Pause festgehalten.
        """
        if pause is not None and pause not in PAUSE_KINDS:
            raise TrackerError("pause_kind_invalid")
        with self.lock:
            now = self._now()
            state = self.store.load_state()
            running = state.get("running")
            if not running:
                return self.status()
            started = _try_parse(running.get("start")) or now
            project_id = running.get("project")
            saved = self._finish_running(state, now)
            state["pause"] = {"start": to_iso(now), "kind": pause or "other"}
            reached = self._check_targets(state, now)
            self.store.save_state(state)
            self._bump()
            self._emit(
                "stopped",
                project=project_id,
                seconds=max(0, int((now - started).total_seconds())),
                saved=saved is not None,
                source=source,
                pause=state["pause"]["kind"],
                at=to_iso(now),
            )
            for notice in reached:
                self._emit("target_reached", **notice)
            return self.status()

    # ------------------------------------------------------------------
    # Pausen
    # ------------------------------------------------------------------

    def _open_pause(self, state: dict, now: datetime):
        """Die Pause, die seit dem letzten Ausstempeln läuft – nur am selben Tag und solange ausgestempelt ist."""
        pause = state.get("pause")
        if not pause or state.get("running"):
            return None
        start = _try_parse(pause.get("start"))
        if start is None or start > now or local_date(start) != local_date(now):
            return None
        kind = pause.get("kind") if pause.get("kind") in PAUSE_KINDS else "other"
        return start, kind

    def _close_pause(self, state: dict, now: datetime) -> None:
        """Beim Einstempeln: hält die Pause seit dem letzten Ausstempeln fest.

        Über Nacht ist es keine Pause, sondern Feierabend; dann wird nichts festgehalten.
        """
        opened = self._open_pause(state, now)
        state["pause"] = None
        if opened is None:
            return
        start, kind = opened
        if (now - start).total_seconds() < MIN_PAUSE_SECONDS:
            return
        key = month_key(local_date(start))
        items = self.store.load_pauses(key)
        items.append({"id": new_id("z"), "start": to_iso(start), "end": to_iso(now), "kind": kind})
        self.store.save_pauses(key, items)

    def set_pause_kind(self, kind) -> dict:
        """Legt nachträglich fest, wofür die laufende Pause ist."""
        if kind not in PAUSE_KINDS:
            raise TrackerError("pause_kind_invalid")
        with self.lock:
            state = self.store.load_state()
            if self._open_pause(state, self._now()) is None:
                raise TrackerError("no_pause", 409)
            state["pause"]["kind"] = kind
            self.store.save_state(state)
            self._bump()
            return self.status()

    def _pauses_between(self, first: date, last: date) -> list:
        """Festgehaltene Pausen, die an den Tagen first bis last begonnen haben: (Pause, Start, Ende)."""
        found = []
        wanted = {month_key(day) for day in (first, last)}
        year, month = first.year, first.month
        while (year, month) <= (last.year, last.month):
            wanted.add(f"{year:04d}-{month:02d}")
            month += 1
            if month > 12:
                year, month = year + 1, 1
        for key in sorted(wanted):
            for item in self.store.load_pauses(key):
                span = _span(item)
                if span is None or not first <= local_date(span[0]) <= last:
                    continue
                found.append((item, span[0], span[1]))
        found.sort(key=lambda entry: entry[1])
        return found

    def _find_pause(self, pause_id):
        if isinstance(pause_id, str):
            for path in sorted(self.store.pauses_dir.glob("*.json"), reverse=True):
                items = self.store.load_pauses(path.stem)
                for index, item in enumerate(items):
                    if item["id"] == pause_id:
                        return path.stem, items, index
        raise TrackerError("pause_not_found", 404)

    def update_pause(self, pause_id, data: dict) -> dict:
        """Ändert die Art einer festgehaltenen Pause."""
        if data.get("kind") not in PAUSE_KINDS:
            raise TrackerError("pause_kind_invalid")
        with self.lock:
            key, items, index = self._find_pause(pause_id)
            items[index] = dict(items[index], kind=data["kind"])
            self.store.save_pauses(key, items)
            self._bump()
            return items[index]

    def delete_pause(self, pause_id) -> None:
        with self.lock:
            key, items, index = self._find_pause(pause_id)
            del items[index]
            self.store.save_pauses(key, items)
            self._bump()

    # ------------------------------------------------------------------
    # Arbeitgeber und Tagessoll
    # ------------------------------------------------------------------

    def _employer_data(self) -> dict:
        data = self.store.load_employers()
        known = {e["id"] for e in data["employers"]}
        if data["general"] not in known:
            data["general"] = None
        return data

    @staticmethod
    def _target_minutes(employer: dict) -> int:
        value = employer.get("target_minutes")
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_TARGET_MINUTES:
            return 0
        return value

    def _employer_lookup(self):
        """Gibt eine Funktion zurück, die zu einem Projekt (oder None für «Allgemein») den Arbeitgeber nennt."""
        data = self._employer_data()
        known = {e["id"] for e in data["employers"]}
        by_project = {p["id"]: p.get("employer") for p in self.store.load_projects()}

        def employer_of(project_id):
            employer = data["general"] if project_id is None else by_project.get(project_id)
            return employer if employer in known else None

        return data, employer_of

    def _clean_employer(self, data: dict, employers: list, current: dict | None = None) -> dict:
        result = dict(current or {})
        if "name" in data or current is None:
            name = data.get("name")
            if not isinstance(name, str) or not " ".join(name.split()):
                raise TrackerError("name_required")
            name = " ".join(name.split())
            if len(name) > MAX_NAME:
                raise TrackerError("name_too_long", max=MAX_NAME)
            for other in employers:
                if other is not current and other["name"].casefold() == name.casefold():
                    raise TrackerError("employer_exists", 409, name=other["name"])
            result["name"] = name
        if "target_minutes" in data or current is None:
            minutes = data.get("target_minutes", 0)
            if isinstance(minutes, bool) or not isinstance(minutes, int) or not 0 <= minutes <= MAX_TARGET_MINUTES:
                raise TrackerError("number_out_of_range", low=0, high=MAX_TARGET_MINUTES)
            result["target_minutes"] = minutes
        return result

    def list_employers(self) -> dict:
        """Alle Arbeitgeber mit Tagessoll und Zahl der Projekte, dazu der Arbeitgeber von «Allgemein»."""
        with self.lock:
            data = self._employer_data()
            counts: dict = {}
            for project in self.store.load_projects():
                counts[project.get("employer")] = counts.get(project.get("employer"), 0) + 1
            return {
                "general": data["general"],
                "employers": [
                    {
                        "id": e["id"],
                        "name": e["name"],
                        "target_minutes": self._target_minutes(e),
                        "projects": counts.get(e["id"], 0) + (1 if data["general"] == e["id"] else 0),
                    }
                    for e in data["employers"]
                ],
            }

    def create_employer(self, payload: dict) -> dict:
        with self.lock:
            data = self._employer_data()
            employer = self._clean_employer(payload, data["employers"])
            employer["id"] = new_id("a")
            data["employers"].append(employer)
            self.store.save_employers(data)
            self._bump()
            return employer

    def update_employer(self, employer_id, payload: dict) -> dict:
        with self.lock:
            data = self._employer_data()
            current = next((e for e in data["employers"] if e["id"] == employer_id), None)
            if current is None:
                raise TrackerError("employer_not_found", 404)
            current.update(self._clean_employer(payload, data["employers"], current))
            self.store.save_employers(data)
            self._bump()
            return current

    def delete_employer(self, employer_id) -> None:
        """Löscht einen Arbeitgeber. Seine Projekte bleiben und gehören danach zu keinem Arbeitgeber."""
        with self.lock:
            data = self._employer_data()
            if not any(e["id"] == employer_id for e in data["employers"]):
                raise TrackerError("employer_not_found", 404)
            data["employers"] = [e for e in data["employers"] if e["id"] != employer_id]
            if data["general"] == employer_id:
                data["general"] = None
            self.store.save_employers(data)
            projects = self.store.load_projects()
            if any(p.get("employer") == employer_id for p in projects):
                for project in projects:
                    if project.get("employer") == employer_id:
                        project["employer"] = None
                self.store.save_projects(projects)
            self._bump()

    def set_general_employer(self, employer_id) -> dict:
        """Schreibt «Allgemein» (Zeit ohne Projekt) einem Arbeitgeber zu, oder keinem (None)."""
        with self.lock:
            data = self._employer_data()
            if employer_id is not None and not any(e["id"] == employer_id for e in data["employers"]):
                raise TrackerError("employer_not_found", 404)
            data["general"] = employer_id
            self.store.save_employers(data)
            self._bump()
            return self.list_employers()

    def _check_employer(self, employer_id):
        if employer_id is None:
            return None
        if not any(e["id"] == employer_id for e in self._employer_data()["employers"]):
            raise TrackerError("employer_not_found", 404)
        return employer_id

    def _employer_day(self, day: date, now: datetime, state: dict) -> list:
        """Arbeitszeit eines Tages pro Arbeitgeber, mit Tagessoll."""
        data, employer_of = self._employer_lookup()
        if not data["employers"]:
            return []
        lo, hi = day_bounds(day)
        seconds: dict = {}
        for project_id, start, end in self._spans(lo, hi, now, state):
            employer = employer_of(project_id)
            if employer is not None:
                seconds[employer] = seconds.get(employer, 0) + overlap_seconds(start, end, lo, hi)
        result = []
        for employer in data["employers"]:
            target = self._target_minutes(employer) * 60
            worked = seconds.get(employer["id"], 0)
            result.append({
                "employer": employer["id"],
                "name": employer["name"],
                "seconds": worked,
                "target_seconds": target,
                "reached": bool(target) and worked >= target,
            })
        return result

    def _check_targets(self, state: dict, now: datetime) -> list:
        """Merkt, wenn heute das Tagessoll eines Arbeitgebers erreicht ist, und hinterlegt einmal einen Hinweis."""
        today = local_date(now).isoformat()
        targets = state.get("targets")
        if not targets or targets.get("date") != today:
            targets = {"date": today, "employers": []}
        reached = []
        for item in self._employer_day(local_date(now), now, state):
            if item["reached"] and item["employer"] not in targets["employers"]:
                targets["employers"].append(item["employer"])
                reached.append({
                    "id": new_id("n"),
                    "type": "target",
                    "created": to_iso(now),
                    "date": today,
                    "employer": item["employer"],
                    "name": item["name"],
                    "target_seconds": item["target_seconds"],
                })
        if reached or state.get("targets") != targets:
            state["targets"] = targets
        if reached:
            # Hinweise von früheren Tagen sind überholt.
            state["notices"] = [
                n for n in state["notices"] if n.get("type") != "target" or n.get("date") == today
            ] + reached
        return reached

    def is_running(self) -> bool:
        """Läuft gerade die Zeit? (Schnelle Abfrage, z. B. für die Bewegungspausen.)"""
        with self.lock:
            return self.store.load_state().get("running") is not None

    def toggle(self, source: str = "ui") -> dict:
        """Ein Druck auf Knopf oder Pedal: ausstempeln, wenn es läuft, sonst mit dem letzten Projekt einstempeln."""
        with self.lock:
            state = self.store.load_state()
            if state.get("running"):
                return self.stop(source)
            return self.start(self._valid_last_project(state), source)

    def update_running(self, data: dict) -> dict:
        """Ändert Kommentar, Projekt oder Startzeit des laufenden Abschnitts."""
        with self.lock:
            now = self._now()
            state = self.store.load_state()
            running = state.get("running")
            if not running:
                raise TrackerError("not_running", 409)
            if "comment" in data:
                running["comment"] = self._clean_comment(data["comment"])
            if "project" in data:
                self._check_project(data["project"], for_start=True)
                running["project"] = data["project"]
                state["last_project"] = data["project"]
            if "start" in data:
                start = self._parse_time(data["start"])
                if start > now:
                    raise TrackerError("in_future")
                if (now - start).total_seconds() > MAX_ENTRY_SECONDS:
                    raise TrackerError("too_long", hours=MAX_ENTRY_SECONDS // 3600)
                for _entry, other_start, other_end in self._entries_between(start, now):
                    raise TrackerError("overlap", 409, start=to_iso(other_start), end=to_iso(other_end))
                if start != _try_parse(running.get("start")):
                    running["edited"] = to_iso(now)  # der Beginn stammt jetzt nicht mehr von der Uhr
                running["start"] = to_iso(start)
            self.store.save_state(state)
            self._bump()
            return self.status()

    # ------------------------------------------------------------------
    # Überblick
    # ------------------------------------------------------------------

    def status(self) -> dict:
        with self.lock:
            now = self._now()
            state = self.store.load_state()
            config = self.store.load_config()
            running = state.get("running")
            current = None
            if running:
                started = _try_parse(running.get("start")) or now
                current = {
                    "id": running["id"],
                    "start": to_iso(started),
                    "project": running.get("project"),
                    "comment": running.get("comment") or "",
                    "seconds": max(0, int((now - started).total_seconds())),
                }
            return {
                "now": to_iso(now),
                "session": self.session,
                "rev": self.rev,
                "running": current,
                "last_project": self._valid_last_project(state),
                "pause": self._pause_status(state, now),
                "today": self._day_summary(local_date(now), now, state),
                "notices": len(state.get("notices") or []),
                "long_running_hours": config["long_running_hours"],
            }

    def _pause_status(self, state: dict, now: datetime):
        opened = self._open_pause(state, now)
        if opened is None:
            return None
        start, kind = opened
        return {"start": to_iso(start), "kind": kind, "seconds": max(0, int((now - start).total_seconds()))}

    def _spans(self, start: datetime, end: datetime, now: datetime, state: dict) -> list:
        """Alle Zeitspannen (Projekt, Start, Ende) im Bereich, den laufenden Abschnitt eingeschlossen."""
        spans = [(entry.get("project"), s, e) for entry, s, e in self._entries_between(start, end)]
        running = state.get("running")
        if running:
            started = _try_parse(running.get("start"))
            if started is not None and started < end and start < now and started < now:
                spans.append((running.get("project"), started, now))
        return spans

    def _day_summary(self, day: date, now: datetime, state: dict) -> dict:
        lo, hi = day_bounds(day)
        total = 0
        per_project: dict = {}
        for project_id, start, end in self._spans(lo, hi, now, state):
            seconds = overlap_seconds(start, end, lo, hi)
            total += seconds
            per_project[project_id] = per_project.get(project_id, 0) + seconds
        ranked = sorted(per_project.items(), key=lambda item: -item[1])
        pauses = self._pauses_between(day, day)
        return {
            "date": day.isoformat(),
            "seconds": total,
            "by_project": [{"project": pid, "seconds": sec} for pid, sec in ranked if sec > 0],
            "employers": self._employer_day(day, now, state),
            "pause_seconds": sum(int((end - start).total_seconds()) for _item, start, end in pauses),
            "pause_count": len(pauses),
        }

    # ------------------------------------------------------------------
    # Abschnitte ansehen und korrigieren
    # ------------------------------------------------------------------

    @staticmethod
    def _check_range(first: date, last: date) -> None:
        if last < first:
            raise TrackerError("range_invalid")
        if (last - first).days + 1 > MAX_RANGE_DAYS:
            raise TrackerError("range_too_long", days=MAX_RANGE_DAYS)

    def list_entries(self, first: date, last: date) -> dict:
        """Alle Abschnitte, die die Tage first bis last berühren, älteste zuerst."""
        with self.lock:
            self._check_range(first, last)
            lo = day_start(first)
            hi = day_start(last + timedelta(days=1))
            now = self._now()
            state = self.store.load_state()
            items = []
            total = 0
            for entry, start, end in self._entries_between(lo, hi):
                inside = overlap_seconds(start, end, lo, hi)
                total += inside
                items.append({
                    "id": entry["id"],
                    "start": to_iso(start),
                    "end": to_iso(end),
                    "project": entry.get("project"),
                    "comment": entry.get("comment") or "",
                    "source": entry.get("source") or "ui",
                    "edited": entry.get("edited"),
                    "seconds": int((end - start).total_seconds()),
                    "seconds_in_range": inside,
                    "running": False,
                })
            running = state.get("running")
            if running:
                started = _try_parse(running.get("start"))
                if started is not None and started < hi and lo < now and started <= now:
                    inside = overlap_seconds(started, now, lo, hi)
                    total += inside
                    items.append({
                        "id": running["id"],
                        "start": to_iso(started),
                        "end": None,
                        "project": running.get("project"),
                        "comment": running.get("comment") or "",
                        "source": running.get("source") or "ui",
                        "edited": running.get("edited"),
                        "seconds": int((now - started).total_seconds()),
                        "seconds_in_range": inside,
                        "running": True,
                    })
            return {"from": first.isoformat(), "to": last.isoformat(), "seconds": total, "entries": items}

    def search(self, text, general_label: str = "") -> dict:
        """Sucht in Kommentaren und Projektnamen. Alle Suchwörter müssen vorkommen. Neueste Treffer zuerst."""
        if not isinstance(text, str) or len(text) > MAX_SEARCH_TEXT:
            raise TrackerError("invalid_input")
        words = fold(text).split()
        if not words:
            raise TrackerError("search_empty")
        with self.lock:
            names = {p["id"]: p["name"] for p in self.store.load_projects()}

            def matches(entry: dict) -> bool:
                project = entry.get("project")
                name = names.get(project, "") if project else general_label
                haystack = fold(f"{entry.get('comment') or ''} {name}")
                return all(word in haystack for word in words)

            now = self._now()
            found = []
            running = self.store.load_state().get("running")
            if running and matches(running):
                started = _try_parse(running.get("start"))
                if started is not None and started <= now:
                    found.append({
                        "id": running["id"],
                        "start": to_iso(started),
                        "end": None,
                        "project": running.get("project"),
                        "comment": running.get("comment") or "",
                        "seconds": int((now - started).total_seconds()),
                        "running": True,
                    })
            for key in self.store.month_keys():
                for entry in self.store.load_month(key):
                    span = _span(entry)
                    if span is None or not matches(entry):
                        continue
                    found.append({
                        "id": entry["id"],
                        "start": to_iso(span[0]),
                        "end": to_iso(span[1]),
                        "project": entry.get("project"),
                        "comment": entry.get("comment") or "",
                        "seconds": int((span[1] - span[0]).total_seconds()),
                        "running": False,
                    })
            found.sort(key=lambda item: parse_iso(item["start"]), reverse=True)
            return {
                "query": text.strip(),
                "total": len(found),
                "truncated": len(found) > SEARCH_LIMIT,
                "entries": found[:SEARCH_LIMIT],
            }

    def _validate_span(self, start: datetime, end: datetime, now: datetime, state: dict, exclude_id=None) -> datetime:
        """Prüft eine von Hand eingegebene Zeitspanne. Gibt das (allenfalls auf jetzt gekürzte) Ende zurück."""
        if end > now:
            if (end - now).total_seconds() > FUTURE_TOLERANCE:
                raise TrackerError("in_future")
            end = now
        if end <= start:
            raise TrackerError("end_before_start")
        if (end - start).total_seconds() > MAX_ENTRY_SECONDS:
            raise TrackerError("too_long", hours=MAX_ENTRY_SECONDS // 3600)
        for entry, other_start, other_end in self._entries_between(start, end):
            if entry.get("id") != exclude_id:
                raise TrackerError("overlap", 409, start=to_iso(other_start), end=to_iso(other_end))
        running = state.get("running")
        if running:
            started = _try_parse(running.get("start"))
            if started is not None and end > started:
                raise TrackerError("overlap_running", 409, start=to_iso(started))
        return end

    def create_entry(self, data: dict) -> dict:
        """Trägt einen Abschnitt von Hand nach."""
        with self.lock:
            if "start" not in data or "end" not in data:
                raise TrackerError("invalid_time")
            start = self._parse_time(data["start"])
            end = self._parse_time(data["end"])
            self._check_project(data.get("project"))
            comment = self._clean_comment(data.get("comment"))
            now = self._now()
            end = self._validate_span(start, end, now, self.store.load_state())
            entry = {
                "id": new_id("e"),
                "start": to_iso(start),
                "end": to_iso(end),
                "project": data.get("project"),
                "comment": comment,
                "source": "manual",
            }
            self._save_entry(entry)
            self._bump()
            return entry

    def update_entry(self, entry_id: str, data: dict) -> dict:
        """Ändert einen gespeicherten Abschnitt. Es werden nur die mitgegebenen Felder geändert.

        "edited" hält fest, wann Beginn oder Ende zuletzt von Hand geändert wurden.
        Ein neuer Kommentar oder ein anderes Projekt ändert die gestempelten Zeiten
        nicht und setzt das Feld deshalb nicht.
        """
        with self.lock:
            key, entries, index = self._find_entry(entry_id)
            entry = dict(entries[index])
            now = self._now()
            if "start" in data or "end" in data:
                before = (_try_parse(entry.get("start")), _try_parse(entry.get("end")))
                start = self._parse_time(data["start"]) if "start" in data else self._parse_time(entry["start"])
                end = self._parse_time(data["end"]) if "end" in data else self._parse_time(entry["end"])
                end = self._validate_span(start, end, now, self.store.load_state(), exclude_id=entry_id)
                entry["start"] = to_iso(start)
                entry["end"] = to_iso(end)
                if (start, end) != before:
                    entry["edited"] = to_iso(now)
            if "project" in data:
                self._check_project(data["project"])
                entry["project"] = data["project"]
            if "comment" in data:
                entry["comment"] = self._clean_comment(data["comment"])
            self._save_entry(entry, old_key=key)
            self._bump()
            return entry

    def delete_entry(self, entry_id: str) -> None:
        with self.lock:
            key, entries, index = self._find_entry(entry_id)
            del entries[index]
            self.store.save_month(key, entries)
            self._bump()

    # ------------------------------------------------------------------
    # Projekte
    # ------------------------------------------------------------------

    def _usage(self) -> dict:
        """Anzahl Abschnitte und Gesamtdauer pro Projekt."""
        usage: dict = {}
        for key in self.store.month_keys():
            for entry in self.store.load_month(key):
                span = _span(entry)
                if span is None:
                    continue
                item = usage.setdefault(entry.get("project"), {"count": 0, "seconds": 0})
                item["count"] += 1
                item["seconds"] += int((span[1] - span[0]).total_seconds())
        return usage

    def list_projects(self, with_usage: bool = False) -> list:
        with self.lock:
            projects = self.store.load_projects()
            usage = self._usage() if with_usage else {}
            employers = {e["id"] for e in self._employer_data()["employers"]}
            result = []
            for project in projects:
                item = {
                    "id": project["id"],
                    "name": project["name"],
                    "color": project.get("color") if _COLOR.match(str(project.get("color"))) else PALETTE[0],
                    "archived": bool(project.get("archived")),
                    "employer": project.get("employer") if project.get("employer") in employers else None,
                }
                if with_usage:
                    used = usage.get(project["id"], {"count": 0, "seconds": 0})
                    item["count"] = used["count"]
                    item["seconds"] = used["seconds"]
                result.append(item)
            return result

    @staticmethod
    def _clean_name(value, projects: list, exclude_id=None) -> str:
        if not isinstance(value, str):
            raise TrackerError("name_required")
        name = " ".join(value.split())
        if not name:
            raise TrackerError("name_required")
        if len(name) > MAX_NAME:
            raise TrackerError("name_too_long", max=MAX_NAME)
        for project in projects:
            if project["id"] != exclude_id and project["name"].casefold() == name.casefold():
                raise TrackerError("name_exists", 409, name=project["name"])
        return name

    def create_project(self, data: dict) -> dict:
        with self.lock:
            projects = self.store.load_projects()
            name = self._clean_name(data.get("name"), projects)
            color = data.get("color")
            if color is None:
                color = PALETTE[len(projects) % len(PALETTE)]
            elif not isinstance(color, str) or not _COLOR.match(color):
                raise TrackerError("color_invalid")
            project = {
                "id": new_id("p"), "name": name, "color": color.lower(), "archived": False,
                "employer": self._check_employer(data.get("employer")),
            }
            projects.append(project)
            self.store.save_projects(projects)
            self._bump()
            return project

    def update_project(self, project_id: str, data: dict) -> dict:
        with self.lock:
            projects = self.store.load_projects()
            project = next((p for p in projects if p["id"] == project_id), None)
            if project is None:
                raise TrackerError("project_not_found", 404)
            if "name" in data:
                project["name"] = self._clean_name(data["name"], projects, exclude_id=project_id)
            if "color" in data:
                if not isinstance(data["color"], str) or not _COLOR.match(data["color"]):
                    raise TrackerError("color_invalid")
                project["color"] = data["color"].lower()
            if "employer" in data:
                project["employer"] = self._check_employer(data["employer"])
            if "archived" in data:
                if not isinstance(data["archived"], bool):
                    raise TrackerError("invalid_input")
                if data["archived"]:
                    running = self.store.load_state().get("running")
                    if running and running.get("project") == project_id:
                        raise TrackerError("project_running", 409, name=project["name"])
                project["archived"] = data["archived"]
            self.store.save_projects(projects)
            self._bump()
            return project

    def delete_project(self, project_id: str) -> None:
        """Löscht ein Projekt. Das geht nur, solange keine Zeit darauf erfasst ist."""
        with self.lock:
            projects = self.store.load_projects()
            project = next((p for p in projects if p["id"] == project_id), None)
            if project is None:
                raise TrackerError("project_not_found", 404)
            state = self.store.load_state()
            running = state.get("running")
            if running and running.get("project") == project_id:
                raise TrackerError("project_running", 409, name=project["name"])
            count = self._usage().get(project_id, {}).get("count", 0)
            if count:
                raise TrackerError("project_in_use", 409, name=project["name"], count=count)
            self.store.save_projects([p for p in projects if p["id"] != project_id])
            if state.get("last_project") == project_id:
                state["last_project"] = None
                self.store.save_state(state)
            self._bump()

    # ------------------------------------------------------------------
    # Auswertung
    # ------------------------------------------------------------------

    def report(self, first: date, last: date) -> dict:
        """Summen pro Tag, Projekt und Arbeitgeber, dazu Pausen und beantwortete Erinnerungen.

        Abschnitte über Mitternacht werden tagesgenau aufgeteilt.
        """
        with self.lock:
            self._check_range(first, last)
            lo = day_start(first)
            hi = day_start(last + timedelta(days=1))
            now = self._now()
            state = self.store.load_state()
            employer_data, employer_of = self._employer_lookup()
            days = {
                day: {"seconds": 0, "employers": {}, "pause_seconds": 0, "moves_done": 0, "moves_skipped": 0}
                for day in iter_days(first, last)
            }
            per_project: dict = {}
            spans = self._spans(lo, hi, now, state)
            for project_id, start, end in spans:
                # Die letzte Sekunde gehört noch zum Abschnitt; so wird ein Ende um Mitternacht nicht dem Folgetag zugerechnet.
                final_day = local_date(end - timedelta(seconds=1))
                employer = employer_of(project_id)
                for day in iter_days(max(first, local_date(start)), min(last, final_day)):
                    day_lo, day_hi = day_bounds(day)
                    seconds = overlap_seconds(start, end, day_lo, day_hi)
                    if seconds:
                        days[day]["seconds"] += seconds
                        per_project[project_id] = per_project.get(project_id, 0) + seconds
                        per_employer = days[day]["employers"]
                        per_employer[employer] = per_employer.get(employer, 0) + seconds
            total = sum(item["seconds"] for item in days.values())
            ranked = sorted(per_project.items(), key=lambda item: -item[1])

            # Arbeitgeber: Summe, und an wie vielen Arbeitstagen das Tagessoll erreicht wurde.
            targets = {e["id"]: self._target_minutes(e) * 60 for e in employer_data["employers"]}
            employers = []
            for employer_id in [e["id"] for e in employer_data["employers"]] + [None]:
                worked = [item["employers"].get(employer_id, 0) for item in days.values()]
                seconds = sum(worked)
                if employer_id is None and not seconds:
                    continue
                target = targets.get(employer_id, 0)
                employers.append({
                    "employer": employer_id,
                    "seconds": seconds,
                    "share": (seconds / total) if total else 0,
                    "target_seconds": target,
                    "days_worked": sum(1 for value in worked if value > 0),
                    "days_met": sum(1 for value in worked if target and value >= target),
                })

            # Pausen zwischen Aus- und Einstempeln
            kinds = {kind: {"kind": kind, "seconds": 0, "count": 0} for kind in PAUSE_KINDS}
            pause_items = []
            for item, start, end in self._pauses_between(first, last):
                seconds = int((end - start).total_seconds())
                kind = item.get("kind") if item.get("kind") in PAUSE_KINDS else "other"
                kinds[kind]["seconds"] += seconds
                kinds[kind]["count"] += 1
                days[local_date(start)]["pause_seconds"] += seconds
                pause_items.append({
                    "id": item["id"], "start": to_iso(start), "end": to_iso(end), "kind": kind, "seconds": seconds,
                })
            pause_items.reverse()

            # Beantwortete Erinnerungen (Bewegungspausen und Arbeitsanker)
            moves = {"move_done": 0, "move_skipped": 0, "anchor_done": 0, "anchor_skipped": 0}
            for key in sorted({month_key(day) for day in days}):
                for item in self.store.load_breaks(key):
                    moment = _try_parse(item.get("at"))
                    name = f"{item.get('kind')}_{item.get('action')}"
                    if moment is None or name not in moves or local_date(moment) not in days:
                        continue
                    moves[name] += 1
                    if item.get("kind") == "move":
                        field = "moves_done" if item.get("action") == "done" else "moves_skipped"
                        days[local_date(moment)][field] += 1

            return {
                "from": first.isoformat(),
                "to": last.isoformat(),
                "seconds": total,
                "count": len(spans),
                "days": [
                    {
                        "date": day.isoformat(),
                        "seconds": item["seconds"],
                        "pause_seconds": item["pause_seconds"],
                        "moves_done": item["moves_done"],
                        "moves_skipped": item["moves_skipped"],
                        "employers": [
                            {"employer": employer_id, "seconds": seconds}
                            for employer_id, seconds in item["employers"].items()
                        ],
                    }
                    for day, item in days.items()
                ],
                "projects": [
                    {
                        "project": pid, "seconds": sec, "share": (sec / total) if total else 0,
                        "employer": employer_of(pid),
                    }
                    for pid, sec in ranked
                ],
                "employers": employers,
                "pauses": {
                    "seconds": sum(item["seconds"] for item in kinds.values()),
                    "count": len(pause_items),
                    "kinds": [item for item in kinds.values() if item["count"]],
                    "items": pause_items[:PAUSE_LIST_LIMIT],
                    "truncated": len(pause_items) > PAUSE_LIST_LIMIT,
                },
                "moves": moves,
            }

    def export_rows(self, first: date, last: date) -> list:
        """Abgeschlossene Abschnitte im Zeitraum für den CSV-Export, älteste zuerst."""
        with self.lock:
            self._check_range(first, last)
            lo = day_start(first)
            hi = day_start(last + timedelta(days=1))
            names = {p["id"]: p["name"] for p in self.store.load_projects()}
            employer_data, employer_of = self._employer_lookup()
            employer_names = {e["id"]: e["name"] for e in employer_data["employers"]}
            rows = []
            for entry, start, end in self._entries_between(lo, hi):
                rows.append({
                    "employer": employer_names.get(employer_of(entry.get("project")), ""),
                    "start": start,
                    "end": end,
                    "project": names.get(entry.get("project")) if entry.get("project") else None,
                    "project_missing": bool(entry.get("project")) and entry.get("project") not in names,
                    "comment": entry.get("comment") or "",
                })
            return rows

    # ------------------------------------------------------------------
    # Start, Lebenszeichen, Ende des Programms
    # ------------------------------------------------------------------

    def recover_on_start(self):
        """Räumt beim Programmstart auf.

        Ist noch ein laufender Abschnitt gespeichert, wurde PYT nicht ordentlich
        beendet (Absturz, Herunterfahren, Stromausfall). Der Abschnitt wird auf
        das letzte Lebenszeichen abgeschlossen und ein Hinweis hinterlegt.
        """
        with self.lock:
            state = self.store.load_state()
            running = state.get("running")
            if not running:
                return None
            now = self._now()
            started = _try_parse(running.get("start"))
            alive = _try_parse(state.get("heartbeat"))
            end = alive or started or now
            if started is not None and end < started:
                end = started
            if end > now:
                end = now
            project_id = running.get("project")
            saved = self._finish_running(state, end, protect_existing=True)
            notice = {
                "id": new_id("n"),
                "type": "recovered",
                "created": to_iso(now),
                "entry": saved["id"] if saved else None,
                "start": to_iso(started) if started else None,
                "end": saved["end"] if saved else to_iso(end),
                "project": project_id,
            }
            state["notices"].append(notice)
            self.store.save_state(state)
            self._bump()
            log.info("Laufender Abschnitt nach unsauberem Ende abgeschlossen: %s", notice)
            return notice

    def heartbeat(self) -> None:
        """Wird alle paar Sekunden aufgerufen, solange PYT läuft.

        Schreibt ein Lebenszeichen, erkennt Lücken (Ruhezustand) und legt einmal
        pro Tag eine Sicherung an.
        """
        with self.lock:
            now = self._now()
            state = self.store.load_state()
            changed = False
            running = state.get("running")
            if running:
                last = _try_parse(state.get("heartbeat"))
                started = _try_parse(running.get("start"))
                if last is not None and (now - last).total_seconds() > GAP_SECONDS:
                    gap_from = max(last, started) if started is not None else last
                    if gap_from < now:
                        state["notices"].append({
                            "id": new_id("n"),
                            "type": "gap",
                            "created": to_iso(now),
                            "from": to_iso(gap_from),
                            "to": to_iso(now),
                            "project": running.get("project"),
                        })
                        self._bump()
                        log.info("Lücke im Lebenszeichen erkannt: %s bis %s", to_iso(gap_from), to_iso(now))
                state["heartbeat"] = to_iso(now)
                changed = True
                reached = self._check_targets(state, now)
                if reached:
                    self._bump()
            else:
                reached = []
            today = local_date(now).isoformat()
            if state.get("last_backup") != today:
                try:
                    self.store.backup(now)
                except Exception:
                    log.exception("Automatische Sicherung fehlgeschlagen")
                state["last_backup"] = today
                changed = True
            if changed:
                self.store.save_state(state)
            for notice in reached:
                self._emit("target_reached", **notice)

    def shutdown(self):
        """Beendet PYT ordentlich: ein laufender Abschnitt wird ausgestempelt."""
        with self.lock:
            state = self.store.load_state()
            if not state.get("running"):
                return None
            saved = self._finish_running(state, self._now())
            self.store.save_state(state)
            self._bump()
            return saved

    # ------------------------------------------------------------------
    # Hinweise
    # ------------------------------------------------------------------

    def list_notices(self) -> list:
        with self.lock:
            return list(self.store.load_state().get("notices") or [])

    def dismiss_notice(self, notice_id: str) -> None:
        with self.lock:
            state = self.store.load_state()
            remaining = [n for n in state["notices"] if n.get("id") != notice_id]
            if len(remaining) == len(state["notices"]):
                raise TrackerError("notice_not_found", 404)
            state["notices"] = remaining
            self.store.save_state(state)
            self._bump()

    def resolve_gap(self, notice_id: str, action: str) -> None:
        """Beantwortet einen Ruhezustands-Hinweis: Lücke abziehen ("cut") oder als Arbeitszeit behalten ("keep")."""
        with self.lock:
            if action not in ("cut", "keep"):
                raise TrackerError("invalid_input")
            state = self.store.load_state()
            notice = next((n for n in state["notices"] if n.get("id") == notice_id), None)
            if notice is None or notice.get("type") != "gap":
                raise TrackerError("notice_not_found", 404)
            if action == "cut":
                gap_from = self._parse_time(notice.get("from"))
                gap_to = self._parse_time(notice.get("to"))
                if gap_to > gap_from:
                    self._cut_interval(state, gap_from, gap_to)
            state["notices"] = [n for n in state["notices"] if n.get("id") != notice_id]
            self.store.save_state(state)
            self._bump()

    def _cut_interval(self, state: dict, gap_from: datetime, gap_to: datetime) -> None:
        """Schneidet die Zeitspanne aus dem laufenden und aus gespeicherten Abschnitten heraus.

        Die Schnittzeiten stammen aus den Lebenszeichen von PYT, also von der Uhr.
        Die Abschnitte gelten deshalb nicht als von Hand geändert.
        """
        min_seconds = self._min_seconds()
        running = state.get("running")
        if running:
            started = _try_parse(running.get("start"))
            if started is not None and started < gap_from:
                if (gap_from - started).total_seconds() >= max(1, min_seconds):
                    first = {
                        "id": new_id("e"),
                        "start": to_iso(started),
                        "end": to_iso(gap_from),
                        "project": running.get("project"),
                        "comment": running.get("comment") or "",
                        "source": running.get("source") or "ui",
                    }
                    if running.get("edited"):
                        first["edited"] = running["edited"]  # sein Beginn war von Hand verschoben
                    self._save_entry(first)
                running["start"] = to_iso(gap_to)
                running.pop("edited", None)
            elif started is not None and started < gap_to:
                running["start"] = to_iso(gap_to)
                running.pop("edited", None)
        for entry, start, end in self._entries_between(gap_from, gap_to):
            if start >= gap_from and end <= gap_to:
                continue  # Liegt ganz in der Lücke (von Hand nachgetragen): nicht anfassen.
            key, entries, index = self._find_entry(entry["id"])
            current = dict(entries[index])
            if start < gap_from and end > gap_to:
                second = dict(current, id=new_id("e"), start=to_iso(gap_to), end=to_iso(end))
                current["end"] = to_iso(gap_from)
                self._save_entry(current, old_key=key)
                self._save_entry(second)
            elif start < gap_from:
                current["end"] = to_iso(gap_from)
                self._save_entry(current, old_key=key)
            else:
                current["start"] = to_iso(gap_to)
                self._save_entry(current, old_key=key)
