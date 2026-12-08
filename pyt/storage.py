"""Datenspeicherung in JSON-Dateien.

Aufbau des Datenordners:

    config.json          Einstellungen
    projects.json        Projekte
    employers.json       Arbeitgeber mit ihrem Tagessoll
    state.json           laufender Abschnitt, Lebenszeichen, Hinweise
    entries/2026-11.json abgeschlossene Zeitabschnitte, eine Datei pro Monat
    health.json          Tagesprogramme für Bewegungspausen und Arbeitsanker
    breaks/2026-11.json  beantwortete Erinnerungen, eine Datei pro Monat
    pauses/2026-11.json  Pausen zwischen Aus- und Einstempeln, eine Datei pro Monat
    backups/             automatische Tagessicherungen (ZIP)

Jede Datei wird zuerst vollständig in eine Hilfsdatei geschrieben und dann
in einem Schritt ersetzt. Ein Absturz mitten im Schreiben hinterlässt deshalb
nie eine halbe Datei.
"""

from __future__ import annotations

import copy
import json
import logging
import os
import re
import threading
import time
import zipfile
from datetime import datetime
from pathlib import Path

log = logging.getLogger("pyt.storage")

# Versionsnummer des Datenformats. Spätere Programmversionen erhöhen sie und
# übernehmen ältere Dateien; ältere Programme verweigern neuere Dateien.
DATA_VERSION = 1

BACKUPS_TO_KEEP = 30

_MONTH_FILE = re.compile(r"^(\d{4}-\d{2})\.json$")

DEFAULT_CONFIG = {
    "port": 16252,
    # «auto» = Sprache des Computers; sonst «de» oder «en» (siehe i18n.LANGUAGES)
    "language": "auto",
    "open_browser_on_start": True,
    "hotkey_primary": "F13",
    "hotkey_secondary": "Ctrl+Alt+Shift+P",
    "sound": True,
    "toast": True,
    "reminder_sound": True,
    "min_entry_seconds": 5,
    "long_running_hours": 10,
}

DEFAULT_STATE = {
    "running": None,
    "heartbeat": None,
    "last_project": None,
    "last_backup": None,
    "notices": [],
    "pause": None,
    "targets": None,
}


class StorageError(Exception):
    """Eine Datendatei konnte nicht gelesen oder geschrieben werden."""

    def __init__(self, code: str, path: Path | None = None, detail: str = ""):
        super().__init__(f"{code}: {path or ''} {detail}".strip())
        self.code = code
        self.path = path
        self.detail = detail


def _replace_with_retry(source: Path, target: Path, attempts: int = 8) -> None:
    """Ersetzt target durch source.

    Unter Windows halten Virenscanner oder ein geöffneter Editor eine Datei
    manchmal kurz fest. Dann wird einige Male neu versucht.
    """
    delay = 0.05
    for attempt in range(attempts):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == attempts - 1:
                raise
            time.sleep(delay)
            delay = min(delay * 2, 0.5)


def _as_int(value, default: int, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return min(max(value, low), high)


def clean_config(raw: dict) -> dict:
    """Ergänzt fehlende Einstellungen und korrigiert unbrauchbare Werte."""
    config = dict(DEFAULT_CONFIG)
    for key, value in raw.items():
        if key != "version":
            config[key] = value
    config["port"] = _as_int(config.get("port"), DEFAULT_CONFIG["port"], 1024, 65535)
    config["min_entry_seconds"] = _as_int(config.get("min_entry_seconds"), 5, 0, 300)
    config["long_running_hours"] = _as_int(config.get("long_running_hours"), 10, 1, 24)
    for key in ("open_browser_on_start", "sound", "toast", "reminder_sound"):
        if not isinstance(config.get(key), bool):
            config[key] = DEFAULT_CONFIG[key]
    for key in ("hotkey_primary", "hotkey_secondary", "language"):
        if not isinstance(config.get(key), str):
            config[key] = DEFAULT_CONFIG[key]
    return config


class Store:
    """Liest und schreibt die JSON-Dateien im Datenordner."""

    def __init__(self, data_dir):
        self.dir = Path(data_dir)
        self.entries_dir = self.dir / "entries"
        self.backup_dir = self.dir / "backups"
        self.config_path = self.dir / "config.json"
        self.projects_path = self.dir / "projects.json"
        self.state_path = self.dir / "state.json"
        self.health_path = self.dir / "health.json"
        self.breaks_dir = self.dir / "breaks"
        self.employers_path = self.dir / "employers.json"
        self.pauses_dir = self.dir / "pauses"
        self._lock = threading.RLock()
        self._cache: dict = {}
        self.entries_dir.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # Lesen und Schreiben einzelner Dateien
    # ------------------------------------------------------------------

    def _read(self, path: Path, default_factory):
        """Liest eine Datei. Unveränderte Dateien kommen aus dem Zwischenspeicher.

        Ob eine Datei unverändert ist, zeigen Änderungszeit und Grösse. Wer eine
        Datei von Hand bearbeitet, sieht die Änderung deshalb sofort im Programm.
        """
        with self._lock:
            try:
                stat = path.stat()
            except FileNotFoundError:
                self._cache.pop(path, None)
                return default_factory()
            except OSError as exc:
                raise StorageError("unreadable", path, str(exc)) from exc
            stamp = (stat.st_mtime_ns, stat.st_size)
            cached = self._cache.get(path)
            if cached and cached[0] == stamp:
                return copy.deepcopy(cached[1])
            try:
                # "utf-8-sig" verkraftet auch Dateien, die ein Editor mit BOM gespeichert hat.
                with open(path, "r", encoding="utf-8-sig") as handle:
                    data = json.load(handle)
            except json.JSONDecodeError as exc:
                raise StorageError("corrupt", path, f"Zeile {exc.lineno}, Spalte {exc.colno}") from exc
            except (OSError, UnicodeDecodeError) as exc:
                raise StorageError("unreadable", path, str(exc)) from exc
            if not isinstance(data, dict):
                raise StorageError("corrupt", path, "kein JSON-Objekt")
            version = data.get("version", 1)
            if isinstance(version, bool) or not isinstance(version, int) or version > DATA_VERSION:
                raise StorageError("newer_version", path, str(version))
            self._cache[path] = (stamp, data)
            return copy.deepcopy(data)

    def _read_lenient(self, path: Path, default_factory):
        """Wie _read, legt aber eine defekte Datei beiseite und nimmt Standardwerte.

        Nur für Dateien, deren Verlust keine erfassten Zeiten kostet
        (Einstellungen, Zustand).
        """
        try:
            return self._read(path, default_factory)
        except StorageError as exc:
            if exc.code != "corrupt":
                raise
            aside = path.with_name(f"{path.name}.defekt-{time.strftime('%Y%m%d-%H%M%S')}")
            try:
                os.replace(path, aside)
                log.error("Datei %s war defekt (%s) und wurde nach %s verschoben", path, exc.detail, aside.name)
            except OSError:
                log.exception("Defekte Datei %s konnte nicht verschoben werden", path)
            self._cache.pop(path, None)
            return default_factory()

    def _write(self, path: Path, data: dict) -> None:
        with self._lock:
            temp = path.with_name(path.name + ".tmp")
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
                with open(temp, "w", encoding="utf-8", newline="\n") as handle:
                    handle.write(text)
                    handle.flush()
                    os.fsync(handle.fileno())
                _replace_with_retry(temp, path)
                stat = path.stat()
            except OSError as exc:
                raise StorageError("write_failed", path, str(exc)) from exc
            self._cache[path] = ((stat.st_mtime_ns, stat.st_size), copy.deepcopy(data))

    # ------------------------------------------------------------------
    # Einstellungen
    # ------------------------------------------------------------------

    def load_config(self) -> dict:
        return clean_config(self._read_lenient(self.config_path, dict))

    def save_config(self, config: dict) -> None:
        data = {"version": DATA_VERSION}
        data.update(clean_config(config))
        self._write(self.config_path, data)

    # ------------------------------------------------------------------
    # Projekte
    # ------------------------------------------------------------------

    def load_projects(self) -> list:
        data = self._read(self.projects_path, dict)
        projects = data.get("projects", [])
        if not isinstance(projects, list):
            raise StorageError("corrupt", self.projects_path, '"projects" ist keine Liste')
        return [
            p for p in projects
            if isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("name"), str)
        ]

    def save_projects(self, projects: list) -> None:
        self._write(self.projects_path, {"version": DATA_VERSION, "projects": projects})

    # ------------------------------------------------------------------
    # Zustand (laufender Abschnitt, Lebenszeichen, Hinweise)
    # ------------------------------------------------------------------

    def load_state(self) -> dict:
        data = self._read_lenient(self.state_path, dict)
        state = copy.deepcopy(DEFAULT_STATE)
        for key, value in data.items():
            if key != "version":
                state[key] = value
        if not isinstance(state.get("running"), dict):
            state["running"] = None
        elif not isinstance(state["running"].get("start"), str) or not isinstance(state["running"].get("id"), str):
            state["running"] = None
        if not isinstance(state.get("notices"), list):
            state["notices"] = []
        state["notices"] = [n for n in state["notices"] if isinstance(n, dict) and isinstance(n.get("id"), str)]
        pause = state.get("pause")
        if not (isinstance(pause, dict) and isinstance(pause.get("start"), str) and isinstance(pause.get("kind"), str)):
            state["pause"] = None
        targets = state.get("targets")
        if not (isinstance(targets, dict) and isinstance(targets.get("date"), str)
                and isinstance(targets.get("employers"), list)):
            state["targets"] = None
        return state

    def save_state(self, state: dict) -> None:
        data = {"version": DATA_VERSION}
        data.update({key: value for key, value in state.items() if key != "version"})
        self._write(self.state_path, data)

    # ------------------------------------------------------------------
    # Zeitabschnitte, eine Datei pro Monat
    # ------------------------------------------------------------------

    def month_path(self, key: str) -> Path:
        return self.entries_dir / f"{key}.json"

    def month_keys(self) -> list:
        """Alle vorhandenen Monate, aufsteigend sortiert, z. B. ["2026-10", "2026-11"]."""
        keys = []
        try:
            names = os.listdir(self.entries_dir)
        except FileNotFoundError:
            return keys
        for name in names:
            match = _MONTH_FILE.match(name)
            if match:
                keys.append(match.group(1))
        return sorted(keys)

    def load_month(self, key: str) -> list:
        path = self.month_path(key)
        data = self._read(path, dict)
        entries = data.get("entries", [])
        if not isinstance(entries, list):
            raise StorageError("corrupt", path, '"entries" ist keine Liste')
        return [
            e for e in entries
            if isinstance(e, dict)
            and isinstance(e.get("id"), str)
            and isinstance(e.get("start"), str)
            and isinstance(e.get("end"), str)
        ]

    def save_month(self, key: str, entries: list) -> None:
        path = self.month_path(key)
        if not entries:
            # Leere Monatsdateien werden entfernt, damit der Ordner übersichtlich bleibt.
            with self._lock:
                self._cache.pop(path, None)
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
                except OSError as exc:
                    raise StorageError("write_failed", path, str(exc)) from exc
            return
        self._write(path, {"version": DATA_VERSION, "month": key, "entries": entries})

    # ------------------------------------------------------------------
    # Tagesprogramme und beantwortete Erinnerungen
    # ------------------------------------------------------------------

    def load_health(self) -> dict:
        """Tagesprogramme, Standardprogramm und der Stand der Aktivitätenliste jedes Programms."""
        data = self._read_lenient(self.health_path, dict)
        programs = data.get("programs")
        progress = data.get("progress")
        return {
            "programs": [p for p in programs if isinstance(p, dict) and isinstance(p.get("id"), str)]
            if isinstance(programs, list) else [],
            "default": data.get("default") if isinstance(data.get("default"), str) else None,
            "progress": {k: v for k, v in progress.items() if isinstance(v, int) and not isinstance(v, bool)}
            if isinstance(progress, dict) else {},
        }

    def save_health(self, data: dict) -> None:
        self._write(self.health_path, {
            "version": DATA_VERSION,
            "default": data.get("default"),
            "programs": data.get("programs", []),
            "progress": data.get("progress", {}),
        })

    def load_breaks(self, key: str) -> list:
        """Beantwortete Erinnerungen eines Monats (key wie "2026-11")."""
        data = self._read_lenient(self.breaks_dir / f"{key}.json", dict)
        items = data.get("breaks", [])
        return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []

    def save_breaks(self, key: str, items: list) -> None:
        self._write(self.breaks_dir / f"{key}.json", {"version": DATA_VERSION, "month": key, "breaks": items})

    # ------------------------------------------------------------------
    # Arbeitgeber und Pausen
    # ------------------------------------------------------------------

    def load_employers(self) -> dict:
        """Arbeitgeber und der Arbeitgeber, dem «Allgemein» (Zeit ohne Projekt) zugeschrieben wird."""
        data = self._read_lenient(self.employers_path, dict)
        employers = data.get("employers")
        return {
            "employers": [
                e for e in employers
                if isinstance(e, dict) and isinstance(e.get("id"), str) and isinstance(e.get("name"), str)
            ] if isinstance(employers, list) else [],
            "general": data.get("general") if isinstance(data.get("general"), str) else None,
        }

    def save_employers(self, data: dict) -> None:
        self._write(self.employers_path, {
            "version": DATA_VERSION,
            "general": data.get("general"),
            "employers": data.get("employers", []),
        })

    def load_pauses(self, key: str) -> list:
        """Pausen eines Monats (key wie "2026-11")."""
        data = self._read_lenient(self.pauses_dir / f"{key}.json", dict)
        items = data.get("pauses", [])
        return [
            item for item in items
            if isinstance(item, dict) and isinstance(item.get("id"), str)
            and isinstance(item.get("start"), str) and isinstance(item.get("end"), str)
        ] if isinstance(items, list) else []

    def save_pauses(self, key: str, items: list) -> None:
        self._write(self.pauses_dir / f"{key}.json", {"version": DATA_VERSION, "month": key, "pauses": items})

    # ------------------------------------------------------------------
    # Sicherungen
    # ------------------------------------------------------------------

    def backup(self, now: datetime, manual: bool = False):
        """Packt alle Datendateien in ein ZIP im Ordner backups.

        Automatisch entsteht höchstens eine Sicherung pro Tag. Gibt den Pfad
        zurück oder None, wenn nichts zu sichern war.
        """
        with self._lock:
            data_files = [self.projects_path] if self.projects_path.exists() else []
            data_files += sorted(self.entries_dir.glob("*.json"))
            if not data_files and not manual:
                return None
            extras = [self.config_path, self.state_path, self.health_path, self.employers_path]
            extras += sorted(self.breaks_dir.glob("*.json"))
            extras += sorted(self.pauses_dir.glob("*.json"))
            files = [p for p in extras if p.exists()] + data_files
            stamp = now.strftime("%Y-%m-%d")
            if manual:
                stamp += now.strftime("_%H%M%S")
            target = self.backup_dir / f"pyt-sicherung-{stamp}.zip"
            if target.exists() and not manual:
                return None
            temp = target.with_name(target.name + ".tmp")
            try:
                self.backup_dir.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as archive:
                    for path in files:
                        archive.write(path, path.relative_to(self.dir).as_posix())
                _replace_with_retry(temp, target)
            except OSError as exc:
                raise StorageError("write_failed", target, str(exc)) from exc
            self._prune_backups()
            return target

    def _prune_backups(self) -> None:
        backups = sorted(self.backup_dir.glob("pyt-sicherung-*.zip"))
        for old in backups[:-BACKUPS_TO_KEEP]:
            try:
                old.unlink()
            except OSError:
                log.warning("Alte Sicherung %s konnte nicht gelöscht werden", old)
