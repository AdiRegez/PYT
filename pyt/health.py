"""Bewegungspausen und Arbeitsanker.

Ein Tagesprogramm legt fest,

- wie oft PYT an eine Bewegungspause erinnert (Frequenz) und welche Aktivitäten
  es dabei der Reihe nach vorschlägt,
- wann nichts passieren soll (Benachrichtigungspausen, z. B. über Mittag),
- zu welchen festen Uhrzeiten ein Arbeitsanker fällig ist (z. B. «Mails checken»).

Es kann mehrere Tagesprogramme geben. Eines davon kann das Standardprogramm
sein; es läuft bei jedem Start von PYT von selbst los.

Wie die Zeit bis zur nächsten Bewegungspause gezählt wird:

- Mit «nur während die Zeit läuft» zählt die gestempelte Arbeitszeit. Wer
  mindestens drei Minuten ausgestempelt ist, hat Pause gemacht; die Zählung
  beginnt von vorn.
- Sonst zählt die Uhrzeit, solange PYT läuft.
- Eine Benachrichtigungspause und der Ruhezustand des Computers gelten als Pause.

Dieses Modul weiss nichts von Fenstern oder Browsern. Wer eine Erinnerung
anzeigen will, meldet sich mit add_listener an.
"""

from __future__ import annotations

import logging
import re
import threading
from datetime import datetime, timedelta

from .core import TrackerError, new_id
from .timeutil import local_date, month_key, to_iso

log = logging.getLogger("pyt.health")

MAX_PROGRAMS = 20
MAX_NAME = 60
MAX_ACTIVITIES = 30
MAX_ACTIVITY = 120
MAX_QUIET = 12
MAX_ANCHORS = 24
MAX_LABEL = 80
MAX_INTERVAL = 240
MAX_MUTE_MINUTES = 12 * 60

# «Später» verschiebt eine Erinnerung um so viele Minuten.
SNOOZE_MINUTES = 5
# Bleibt der Takt länger aus, war der Computer im Ruhezustand. Das zählt als Pause.
LONG_GAP_SECONDS = 120
# So lange ausgestempelt zu sein zählt als Pause.
IDLE_RESET_SECONDS = 180

_TIME = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def _clock_time(value) -> str:
    if not isinstance(value, str) or not _TIME.match(value.strip()):
        raise TrackerError("invalid_time")
    return value.strip()


def _text(value, limit: int, required: bool = True) -> str:
    if value is None and not required:
        return ""
    if not isinstance(value, str):
        raise TrackerError("invalid_input")
    text = " ".join(value.split())
    if required and not text:
        raise TrackerError("invalid_input")
    if len(text) > limit:
        raise TrackerError("text_too_long", max=limit)
    return text


def clean_program(data: dict, others: list) -> dict:
    """Prüft die Angaben zu einem Tagesprogramm und bringt sie in die gespeicherte Form.

    others: Namen der übrigen Programme (für die Prüfung auf doppelte Namen).
    """
    if not isinstance(data, dict):
        raise TrackerError("invalid_input")

    name = data.get("name")
    if not isinstance(name, str) or not " ".join(name.split()):
        raise TrackerError("name_required")
    name = " ".join(name.split())
    if len(name) > MAX_NAME:
        raise TrackerError("name_too_long", max=MAX_NAME)
    if name.casefold() in (other.casefold() for other in others):
        raise TrackerError("program_name_exists", 409, name=name)

    interval = data.get("interval_minutes", 0)
    if isinstance(interval, bool) or not isinstance(interval, int) or not 0 <= interval <= MAX_INTERVAL:
        raise TrackerError("number_out_of_range", low=0, high=MAX_INTERVAL)

    only_while_working = data.get("only_while_working", True)
    if not isinstance(only_while_working, bool):
        raise TrackerError("invalid_input")

    raw_activities = data.get("activities", [])
    if not isinstance(raw_activities, list) or len(raw_activities) > MAX_ACTIVITIES:
        raise TrackerError("invalid_input")
    activities = [text for text in (_text(item, MAX_ACTIVITY, required=False) for item in raw_activities) if text]

    raw_quiet = data.get("quiet", [])
    if not isinstance(raw_quiet, list) or len(raw_quiet) > MAX_QUIET:
        raise TrackerError("invalid_input")
    quiet = []
    for item in raw_quiet:
        if not isinstance(item, dict):
            raise TrackerError("invalid_input")
        start, end = _clock_time(item.get("from")), _clock_time(item.get("to"))
        if end <= start:
            raise TrackerError("quiet_invalid", start=start, end=end)
        quiet.append({"from": start, "to": end, "label": _text(item.get("label"), MAX_LABEL, required=False)})
    quiet.sort(key=lambda item: (item["from"], item["to"]))

    raw_anchors = data.get("anchors", [])
    if not isinstance(raw_anchors, list) or len(raw_anchors) > MAX_ANCHORS:
        raise TrackerError("invalid_input")
    anchors = []
    for item in raw_anchors:
        if not isinstance(item, dict):
            raise TrackerError("invalid_input")
        label = item.get("label")
        if not isinstance(label, str) or not label.strip():
            raise TrackerError("anchor_needs_label")
        anchors.append({"time": _clock_time(item.get("time")), "label": _text(label, MAX_LABEL)})
    anchors.sort(key=lambda item: item["time"])

    return {
        "name": name,
        "interval_minutes": interval,
        "only_while_working": only_while_working,
        "activities": activities,
        "quiet": quiet,
        "anchors": anchors,
    }


def _stored(program: dict) -> dict:
    """Ein gespeichertes Programm in verlässlicher Form (auch wenn die Datei von Hand bearbeitet wurde)."""
    try:
        clean = clean_program(program, [])
    except TrackerError:
        clean = {
            "name": str(program.get("name") or "?")[:MAX_NAME],
            "interval_minutes": 0,
            "only_while_working": True,
            "activities": [],
            "quiet": [],
            "anchors": [],
        }
    clean["id"] = program["id"]
    return clean


class HealthService:
    """Führt das Tagesprogramm aus und verwaltet die Programme.

    clock      – liefert mit now() die aktuelle Zeit
    is_working – Funktion, die sagt, ob gerade die Zeit läuft (eingestempelt)
    example    – Angaben für ein Beispielprogramm, das beim allerersten Start angelegt wird
    """

    def __init__(self, store, clock, is_working, example: dict | None = None):
        self.store = store
        self.clock = clock
        self._is_working = is_working
        self._example = example
        self.lock = threading.RLock()
        # Zähler, der bei jeder Änderung steigt. Die Oberfläche lädt nur neu, wenn er sich ändert.
        self.rev = 1
        self._listeners: list = []
        self._active = None  # Kennung des Programms, das heute läuft
        self._elapsed = 0.0  # gezählte Sekunden seit der letzten Bewegungspause
        self._idle = 0.0  # Sekunden, seit nicht mehr gearbeitet wird
        self._last_tick = None
        self._pending = None  # die Erinnerung, die gerade angezeigt wird
        self._waiting: list = []  # fällige Erinnerungen, die noch nicht angezeigt werden können
        self._muted_until = None

    # ------------------------------------------------------------------
    # Hilfen
    # ------------------------------------------------------------------

    def add_listener(self, callback) -> None:
        """callback(ereignis, daten): "reminder" = Erinnerung anzeigen, "cleared" = Erinnerung ist erledigt."""
        self._listeners.append(callback)

    def _emit(self, events: list) -> None:
        for event, payload in events:
            for callback in list(self._listeners):
                try:
                    callback(event, payload)
                except Exception:  # Ein fehlerhafter Zuhörer darf die Erinnerungen nicht stören.
                    log.exception("Fehler in einem Empfänger für Erinnerungen")

    def _bump(self) -> None:
        self.rev += 1

    def _programs(self, data: dict) -> list:
        return [_stored(program) for program in data["programs"]]

    def _find(self, data: dict, program_id):
        for index, program in enumerate(data["programs"]):
            if program["id"] == program_id:
                return index
        raise TrackerError("program_not_found", 404)

    def _active_program(self, data: dict | None = None):
        if self._active is None:
            return None
        data = data or self.store.load_health()
        for program in data["programs"]:
            if program["id"] == self._active:
                return _stored(program)
        self._active = None  # Das Programm wurde inzwischen gelöscht.
        return None

    @staticmethod
    def _quiet_at(program: dict, now: datetime):
        clock = now.strftime("%H:%M")
        for item in program["quiet"]:
            if item["from"] <= clock < item["to"]:
                return item
        return None

    @staticmethod
    def _at(now: datetime, clock: str) -> datetime:
        """Die Uhrzeit clock ("HH:MM") am heutigen Tag."""
        hour, minute = int(clock[:2]), int(clock[3:])
        return datetime(now.year, now.month, now.day, hour, minute).astimezone()

    @staticmethod
    def _public(item: dict) -> dict:
        return {key: item[key] for key in ("id", "kind", "text", "since", "program", "program_name", "test")}

    def _item(self, kind: str, text: str, now: datetime, program: dict | None, test: bool = False) -> dict:
        return {
            "id": new_id("r"),
            "kind": kind,
            "text": text,
            "since": to_iso(now),
            "program": program["id"] if program else None,
            "program_name": program["name"] if program else "",
            "test": test,
            "not_before": None,
        }

    def _next_activity(self, program: dict, advance: bool = True) -> str:
        """Die nächste Aktivität aus der Liste des Programms; danach rückt die Liste eins weiter."""
        activities = program["activities"]
        if not activities:
            return ""
        data = self.store.load_health()
        position = data["progress"].get(program["id"], 0) % len(activities)
        if advance:
            data["progress"][program["id"]] = (position + 1) % len(activities)
            self.store.save_health(data)
        return activities[position]

    def _move_open(self) -> bool:
        if self._pending is not None and self._pending["kind"] == "move" and not self._pending["test"]:
            return True
        return any(item["kind"] == "move" and not item["test"] for item in self._waiting)

    def _reset_runtime(self, now: datetime) -> list:
        """Setzt die Zählung zurück (anderes Programm gewählt). Gibt die Ereignisse dazu zurück."""
        events = []
        if self._pending is not None:
            events.append(("cleared", {"id": self._pending["id"], "action": "cancelled"}))
        self._pending = None
        self._waiting = []
        self._elapsed = 0.0
        self._idle = 0.0
        self._last_tick = now
        return events

    def _show_next(self, now: datetime, quiet) -> list:
        """Zeigt die nächste wartende Erinnerung an, sobald nichts dagegen spricht."""
        if self._muted_until is not None and now >= self._muted_until:
            self._muted_until = None
            self._bump()
        if self._pending is not None or self._muted_until is not None or quiet is not None:
            return []
        for index, item in enumerate(self._waiting):
            if item["not_before"] is not None and now < item["not_before"]:
                continue
            self._pending = self._waiting.pop(index)
            self._pending["since"] = to_iso(now)
            self._pending["not_before"] = None
            self._bump()
            return [("reminder", self._public(self._pending))]
        return []

    # ------------------------------------------------------------------
    # Ablauf
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Beim Programmstart: legt beim allerersten Mal ein Beispielprogramm an und startet das Standardprogramm."""
        with self.lock:
            if self._example and not self.store.health_path.exists():
                try:
                    program = clean_program(self._example, [])
                    program["id"] = new_id("g")
                    self.store.save_health({"default": None, "programs": [program], "progress": {}})
                except TrackerError:
                    log.exception("Beispielprogramm ist nicht brauchbar")
            data = self.store.load_health()
            ids = [program["id"] for program in data["programs"]]
            self._active = data["default"] if data["default"] in ids else None
            self._reset_runtime(self.clock.now())
            self._bump()
            if self._active:
                log.info("Tagesprogramm %s läuft", self._active)

    def tick(self) -> None:
        """Wird jede Sekunde aufgerufen: zählt die Zeit und stellt fällige Erinnerungen bereit."""
        now = self.clock.now()
        working_now = bool(self._is_working())  # vor der eigenen Sperre, damit sich zwei Sperren nie verschränken
        with self.lock:
            previous, self._last_tick = self._last_tick, now
            program = self._active_program()
            if program is None:
                quiet = None
            else:
                quiet = self._quiet_at(program, now)
                delta = (now - previous).total_seconds() if previous is not None else 0.0
                working = working_now or not program["only_while_working"]
                if delta > LONG_GAP_SECONDS:
                    # Ruhezustand: Das war eine Pause. Was in dieser Zeit fällig gewesen wäre, entfällt.
                    self._elapsed = 0.0
                    self._idle = 0.0
                    self._waiting = [item for item in self._waiting if item["kind"] != "move"]
                elif delta > 0:
                    if quiet is not None:
                        self._elapsed = 0.0
                        self._idle = 0.0
                        self._waiting = []
                    elif working:
                        self._elapsed += delta
                        self._idle = 0.0
                    else:
                        self._idle += delta
                        if self._idle >= IDLE_RESET_SECONDS:
                            self._elapsed = 0.0
                            self._waiting = [item for item in self._waiting if item["kind"] != "move"]
                    if quiet is None and working:
                        for anchor in program["anchors"]:
                            if previous < self._at(now, anchor["time"]) <= now:
                                self._waiting.append(self._item("anchor", anchor["label"], now, program))
                        interval = program["interval_minutes"] * 60
                        if interval and self._elapsed >= interval and not self._move_open():
                            self._waiting.append(self._item("move", self._next_activity(program), now, program))
            events = self._show_next(now, quiet)
        self._emit(events)

    def answer(self, item_id, action) -> dict:
        """Beantwortet die angezeigte Erinnerung: "done" (gemacht), "skip" (auslassen) oder "snooze" (später)."""
        if action not in ("done", "skip", "snooze"):
            raise TrackerError("invalid_input")
        with self.lock:
            item = self._pending
            if item is None or item["id"] != item_id:
                raise TrackerError("reminder_gone", 409)
            now = self.clock.now()
            self._pending = None
            if action == "snooze":
                item["not_before"] = now + timedelta(minutes=SNOOZE_MINUTES)
                self._waiting.insert(0, item)
            else:
                if item["kind"] == "move":
                    self._elapsed = 0.0
                if not item["test"]:
                    self._log(item, action, now)
            self._bump()
            events = [("cleared", {"id": item["id"], "action": action})]
            program = self._active_program()
            events += self._show_next(now, self._quiet_at(program, now) if program else None)
        self._emit(events)
        return self.overview()

    def test_reminder(self) -> dict:
        """Zeigt sofort eine Erinnerung zum Ausprobieren. Sie zählt nicht mit."""
        with self.lock:
            events = []
            if self._pending is None:
                now = self.clock.now()
                program = self._active_program()
                text = self._next_activity(program, advance=False) if program else ""
                self._pending = self._item("move", text, now, program, test=True)
                self._bump()
                events.append(("reminder", self._public(self._pending)))
        self._emit(events)
        return self.overview()

    def mute(self, minutes) -> dict:
        """Ruhe für so viele Minuten, "today" für den Rest des Tages, 0 hebt die Ruhe auf."""
        with self.lock:
            now = self.clock.now()
            events = []
            if minutes == "today":
                tomorrow = local_date(now) + timedelta(days=1)
                self._muted_until = datetime(tomorrow.year, tomorrow.month, tomorrow.day).astimezone()
            elif isinstance(minutes, bool) or not isinstance(minutes, int) or not 0 <= minutes <= MAX_MUTE_MINUTES:
                raise TrackerError("number_out_of_range", low=0, high=MAX_MUTE_MINUTES)
            elif minutes == 0:
                self._muted_until = None
            else:
                self._muted_until = now + timedelta(minutes=minutes)
            if self._muted_until is not None and self._pending is not None:
                # Die angezeigte Erinnerung wartet, bis die Ruhe vorbei ist – auch wenn sie vorzeitig endet.
                # Zurückgehalten wird sie in _show_next durch die Ruhe selbst, nicht durch eine eigene Uhrzeit.
                item, self._pending = self._pending, None
                if not item["test"]:
                    self._waiting.insert(0, item)
                events.append(("cleared", {"id": item["id"], "action": "muted"}))
            self._bump()
            program = self._active_program()
            events += self._show_next(now, self._quiet_at(program, now) if program else None)
        self._emit(events)
        return self.overview()

    def _log(self, item: dict, action: str, now: datetime) -> None:
        key = month_key(now)
        try:
            items = self.store.load_breaks(key)
            items.append({
                "id": new_id("b"),
                "at": to_iso(now),
                "kind": item["kind"],
                "text": item["text"],
                "action": "done" if action == "done" else "skipped",
                "program": item["program_name"],
            })
            self.store.save_breaks(key, items)
        except Exception:  # Das Protokoll ist Beiwerk; ein Fehler darf die Antwort nicht verhindern.
            log.exception("Erinnerung konnte nicht protokolliert werden")

    # ------------------------------------------------------------------
    # Programme verwalten
    # ------------------------------------------------------------------

    def create_program(self, payload: dict) -> dict:
        with self.lock:
            data = self.store.load_health()
            if len(data["programs"]) >= MAX_PROGRAMS:
                raise TrackerError("too_many_programs", 409, max=MAX_PROGRAMS)
            program = clean_program(payload, [str(p.get("name", "")) for p in data["programs"]])
            program["id"] = new_id("g")
            data["programs"].append(program)
            self.store.save_health(data)
            self._bump()
            return self.overview()

    def update_program(self, program_id, payload: dict) -> dict:
        with self.lock:
            data = self.store.load_health()
            index = self._find(data, program_id)
            others = [str(p.get("name", "")) for i, p in enumerate(data["programs"]) if i != index]
            program = clean_program(payload, others)
            program["id"] = program_id
            data["programs"][index] = program
            self.store.save_health(data)
            self._bump()
            return self.overview()

    def delete_program(self, program_id) -> dict:
        with self.lock:
            data = self.store.load_health()
            index = self._find(data, program_id)
            del data["programs"][index]
            data["progress"].pop(program_id, None)
            if data["default"] == program_id:
                data["default"] = None
            self.store.save_health(data)
            events = []
            if self._active == program_id:
                self._active = None
                events = self._reset_runtime(self.clock.now())
            self._bump()
        self._emit(events)
        return self.overview()

    def set_default(self, program_id) -> dict:
        """Legt fest, welches Programm bei jedem Start von PYT losläuft (None = keines)."""
        with self.lock:
            data = self.store.load_health()
            if program_id is not None:
                self._find(data, program_id)
            data["default"] = program_id
            self.store.save_health(data)
            self._bump()
            return self.overview()

    def set_active(self, program_id) -> dict:
        """Wählt das Programm für heute (None = heute keine Erinnerungen)."""
        with self.lock:
            if program_id is not None:
                self._find(self.store.load_health(), program_id)
            self._active = program_id
            events = self._reset_runtime(self.clock.now())
            self._bump()
        self._emit(events)
        return self.overview()

    # ------------------------------------------------------------------
    # Auskunft
    # ------------------------------------------------------------------

    def status(self) -> dict:
        """Knappe Auskunft für die laufende Abfrage der Oberfläche."""
        with self.lock:
            return {
                "rev": self.rev,
                "active": self._active,
                "pending": self._public(self._pending) if self._pending else None,
                "muted_until": to_iso(self._muted_until) if self._muted_until else None,
            }

    def _counts(self, first, last) -> dict:
        counts = {"move_done": 0, "move_skipped": 0, "anchor_done": 0, "anchor_skipped": 0}
        keys = {first.strftime("%Y-%m"), last.strftime("%Y-%m")}
        for key in sorted(keys):
            for item in self.store.load_breaks(key):
                day = str(item.get("at", ""))[:10]
                name = f"{item.get('kind')}_{item.get('action')}"
                if first.isoformat() <= day <= last.isoformat() and name in counts:
                    counts[name] += 1
        return counts

    def overview(self) -> dict:
        """Alles für die Ansicht «Pausen»: Programme, Stand von heute, Tagesplan und Zählung."""
        working_now = bool(self._is_working())
        with self.lock:
            now = self.clock.now()
            data = self.store.load_health()
            programs = self._programs(data)
            program = self._active_program(data)
            quiet = self._quiet_at(program, now) if program else None
            next_move = None
            plan = []
            if program:
                if program["interval_minutes"]:
                    next_move = max(0, int(program["interval_minutes"] * 60 - self._elapsed))
                clock = now.strftime("%H:%M")
                for item in program["anchors"]:
                    plan.append({"kind": "anchor", "time": item["time"], "label": item["label"],
                                 "past": item["time"] <= clock})
                for item in program["quiet"]:
                    plan.append({"kind": "quiet", "time": item["from"], "to": item["to"], "label": item["label"],
                                 "past": item["to"] <= clock, "now": item is quiet})
                plan.sort(key=lambda item: item["time"])
            today = local_date(now)
            return {
                "rev": self.rev,
                "now": to_iso(now),
                "programs": programs,
                "default": data["default"] if data["default"] in [p["id"] for p in programs] else None,
                "active": program["id"] if program else None,
                "working": working_now,
                "counts_work_time": bool(program and program["only_while_working"]),
                "pending": self._public(self._pending) if self._pending else None,
                "muted_until": to_iso(self._muted_until) if self._muted_until else None,
                "quiet": {"to": quiet["to"], "label": quiet["label"]} if quiet else None,
                "next_move_seconds": next_move,
                "move_open": self._move_open(),
                "plan": plan,
                "today": self._counts(today, today),
                "week": self._counts(today - timedelta(days=6), today),
                "snooze_minutes": SNOOZE_MINUTES,
            }
