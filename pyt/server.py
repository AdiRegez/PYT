"""Lokaler Webserver.

Er liefert die Weboberfläche aus und beantwortet deren Anfragen (JSON).

Sicherheit:
- Der Server lauscht nur auf 127.0.0.1. Andere Geräte im Netz erreichen ihn nicht.
- Er prüft den Host-Kopf (Schutz gegen DNS-Rebinding) sowie Origin und
  Sec-Fetch-Site (Schutz gegen fremde Webseiten, die im Hintergrund Anfragen
  an diesen Computer schicken).
- Ändernde Anfragen brauchen zusätzlich den Kopf "X-PYT-Request: 1", den eine
  fremde Webseite nicht setzen kann.
- Die Weboberfläche darf laut Content-Security-Policy nichts aus dem Internet
  nachladen.
"""

from __future__ import annotations

import http.client
import json
import logging
import os
import re
import select
import socket
import socketserver
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import APP_NAME, __copyright__, __license__, __version__
from .core import TrackerError
from .csvexport import build_csv, list_separator
from .health import HealthService
from .hotkey import HotkeyError, parse_combo
from .i18n import AUTO, LANGUAGES, resolve_language
from .links import website_links
from .storage import StorageError
from .timeutil import parse_date, parse_iso

log = logging.getLogger("pyt.server")

HOST = "127.0.0.1"
MAX_BODY_BYTES = 1_000_000
PORT_ATTEMPTS = 10

# Sofortmeldungen an die Weboberfläche (/api/events). Eine offene Verbindung pro Browser genügt;
# die Seite teilt sie zwischen ihren Tabs. Die Grenze schützt nur vor einer Flut von Verbindungen.
EVENT_STREAM_LIMIT = 16
EVENT_CHECK_SECONDS = 0.25   # so oft schaut eine offene Verbindung nach Änderungen
EVENT_PING_SECONDS = 15      # Lebenszeichen, damit eine tote Verbindung auffällt
EVENT_RETRY_MS = 3000        # nach so langer Pause verbindet sich der Browser neu

MIME_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
    ".txt": "text/plain; charset=utf-8",
}

CONTENT_SECURITY_POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)

_ID = r"(?P<id>[A-Za-z0-9_]{1,40})"


class AppContext:
    """Alles, was der Server zum Antworten braucht."""

    def __init__(self, tracker, store, i18n, hotkeys, web_dir, data_dir, health=None):
        self.tracker = tracker
        self.store = store
        self.i18n = i18n
        self.hotkeys = hotkeys
        # Bewegungspausen und Arbeitsanker
        self.health = health or HealthService(store, tracker.clock, tracker.is_running)
        self.web_dir = Path(web_dir)
        self.data_dir = Path(data_dir)
        self.port = None
        # Wird nach geänderten Einstellungen aufgerufen (z. B. um Tastenkürzel neu anzumelden).
        self.on_settings_changed = None
        # Beendet PYT (für den Knopf in den Einstellungen).
        self.on_quit = None
        # "shown" = Programmfenster ist offen, "off" = bewusst ohne Fenster gestartet,
        # "failed" = Fenster liess sich nicht öffnen (z. B. weil tkinter fehlt).
        self.window_state = "off"
        # Offene Verbindungen für Sofortmeldungen; gesetzt, sobald der Server aufhört.
        self.stopping = threading.Event()
        self._streams = 0
        self._streams_lock = threading.Lock()

    def change_mark(self) -> dict:
        """Ein kleiner Fingerabdruck des Stands. Ändert er sich, holt die Seite den Stand neu.

        Die Zähler steigen bei jeder Änderung an Zeiten, Projekten, Pausen und Erinnerungen,
        egal ob sie vom Pedal, aus dem Programmfenster oder aus einem anderen Tab kam.
        """
        return {
            "session": self.tracker.session, "rev": self.tracker.rev,
            "health": self.health.rev, "window": self.window_state,
            # Wechselt die Sprache, laden auch die anderen offenen Tabs ihre Texte neu.
            "lang": self.i18n.language,
        }

    def open_stream(self) -> bool:
        with self._streams_lock:
            if self._streams >= EVENT_STREAM_LIMIT:
                return False
            self._streams += 1
            return True

    def close_stream(self) -> None:
        with self._streams_lock:
            self._streams = max(0, self._streams - 1)


class ApiError(Exception):
    def __init__(self, status: int, code: str, **params):
        super().__init__(code)
        self.status = status
        self.code = code
        self.params = params


class Request:
    def __init__(self, method: str, match, query: dict, body: dict):
        self.method = method
        self.match = match
        self.query = query
        self.body = body


class EventStream:
    """Antwort, die offen bleibt und Änderungen meldet, sobald sie geschehen (Server-Sent Events)."""


class Download:
    """Eine Antwort, die der Browser als Datei speichert."""

    def __init__(self, data: bytes, content_type: str, filename: str):
        self.data = data
        self.content_type = content_type
        self.filename = filename


# ----------------------------------------------------------------------
# Schnittstelle (API)
# ----------------------------------------------------------------------

ROUTES: list = []


def route(method: str, pattern: str):
    regex = re.compile("^" + pattern + "$")

    def decorator(func):
        ROUTES.append((method, regex, func))
        return func

    return decorator


def _date_range(query: dict):
    try:
        return parse_date(query.get("from", "")), parse_date(query.get("to", ""))
    except ValueError:
        raise ApiError(400, "invalid_date") from None


def _pick(body: dict, *keys) -> dict:
    return {key: body[key] for key in keys if key in body}


def _full_status(ctx: AppContext) -> dict:
    status = ctx.tracker.status()
    status["hotkeys"] = ctx.hotkeys.status()
    status["version"] = __version__
    status["window"] = ctx.window_state
    status["health"] = ctx.health.status()
    status["language"] = ctx.i18n.language
    return status


@route("GET", "/api/ping")
def api_ping(ctx, request):
    # Die Seite fragt hier beim Laden auch nach der Sprache, in der sie ihre Texte holen soll,
    # und nach den Verweisen auf die Webseite von PYT. Abgerufen wird die Webseite dabei nicht.
    return {
        "app": APP_NAME,
        "version": __version__,
        "language": ctx.i18n.language,
        "links": website_links(ctx.i18n.language),
    }


@route("GET", "/api/status")
def api_status(ctx, request):
    return _full_status(ctx)


@route("GET", "/api/events")
def api_events(ctx, request):
    """Meldet jede Änderung sofort. So wechselt das Favicon auch in einem Tab, der gerade nicht offen ist:
    Zeitgeber bremsen Browser in Hintergrund-Tabs stark, eintreffende Meldungen nicht."""
    if ctx.stopping.is_set() or not ctx.open_stream():
        raise ApiError(503, "busy")
    return EventStream()


@route("POST", "/api/toggle")
def api_toggle(ctx, request):
    ctx.tracker.toggle("ui")
    return _full_status(ctx)


@route("POST", "/api/start")
def api_start(ctx, request):
    ctx.tracker.start(request.body.get("project"), "ui")
    return _full_status(ctx)


@route("POST", "/api/stop")
def api_stop(ctx, request):
    ctx.tracker.stop("ui", request.body.get("pause"))
    return _full_status(ctx)


@route("POST", "/api/pause")
def api_pause_kind(ctx, request):
    ctx.tracker.set_pause_kind(request.body.get("kind"))
    return _full_status(ctx)


@route("PATCH", "/api/pauses/" + _ID)
def api_update_pause(ctx, request):
    return ctx.tracker.update_pause(request.match.group("id"), _pick(request.body, "kind"))


@route("DELETE", "/api/pauses/" + _ID)
def api_delete_pause(ctx, request):
    ctx.tracker.delete_pause(request.match.group("id"))
    return {"ok": True}


@route("GET", "/api/employers")
def api_employers(ctx, request):
    return ctx.tracker.list_employers()


@route("POST", "/api/employers")
def api_create_employer(ctx, request):
    return ctx.tracker.create_employer(_pick(request.body, "name", "target_minutes"))


@route("PATCH", "/api/employers/" + _ID)
def api_update_employer(ctx, request):
    return ctx.tracker.update_employer(request.match.group("id"), _pick(request.body, "name", "target_minutes"))


@route("DELETE", "/api/employers/" + _ID)
def api_delete_employer(ctx, request):
    ctx.tracker.delete_employer(request.match.group("id"))
    return {"ok": True}


@route("POST", "/api/employers/general")
def api_general_employer(ctx, request):
    return ctx.tracker.set_general_employer(request.body.get("employer"))


@route("PATCH", "/api/running")
def api_update_running(ctx, request):
    ctx.tracker.update_running(_pick(request.body, "start", "project", "comment"))
    return _full_status(ctx)


@route("GET", "/api/entries")
def api_entries(ctx, request):
    first, last = _date_range(request.query)
    return ctx.tracker.list_entries(first, last)


@route("GET", "/api/search")
def api_search(ctx, request):
    return ctx.tracker.search(request.query.get("q", ""), ctx.i18n.t("project.general"))


@route("POST", "/api/entries")
def api_create_entry(ctx, request):
    return ctx.tracker.create_entry(_pick(request.body, "start", "end", "project", "comment"))


@route("PATCH", "/api/entries/" + _ID)
def api_update_entry(ctx, request):
    data = _pick(request.body, "start", "end", "project", "comment")
    return ctx.tracker.update_entry(request.match.group("id"), data)


@route("DELETE", "/api/entries/" + _ID)
def api_delete_entry(ctx, request):
    ctx.tracker.delete_entry(request.match.group("id"))
    return {"ok": True}


@route("GET", "/api/projects")
def api_projects(ctx, request):
    return {"projects": ctx.tracker.list_projects(with_usage=request.query.get("usage") == "1")}


@route("POST", "/api/projects")
def api_create_project(ctx, request):
    return ctx.tracker.create_project(_pick(request.body, "name", "color", "employer"))


@route("PATCH", "/api/projects/" + _ID)
def api_update_project(ctx, request):
    data = _pick(request.body, "name", "color", "archived", "employer")
    return ctx.tracker.update_project(request.match.group("id"), data)


@route("DELETE", "/api/projects/" + _ID)
def api_delete_project(ctx, request):
    ctx.tracker.delete_project(request.match.group("id"))
    return {"ok": True}


@route("GET", "/api/report")
def api_report(ctx, request):
    first, last = _date_range(request.query)
    return ctx.tracker.report(first, last)


@route("GET", "/api/export.csv")
def api_export(ctx, request):
    first, last = _date_range(request.query)
    t = ctx.i18n.t
    labels = {
        "date": t("csv.date"),
        "start": t("csv.start"),
        "end": t("csv.end"),
        "duration": t("csv.duration"),
        "minutes": t("csv.minutes"),
        "project": t("csv.project"),
        "comment": t("csv.comment"),
        "employer": t("csv.employer"),
        "general": t("project.general"),
        "unknown_project": t("project.unknown"),
    }
    data = build_csv(ctx.tracker.export_rows(first, last), labels, list_separator(ctx.i18n.language))
    return Download(data, "text/csv; charset=utf-8", f"pyt-export_{first.isoformat()}_{last.isoformat()}.csv")


# ---------------------------------------------------------------- Bewegungspausen und Arbeitsanker

_PROGRAM_FIELDS = ("name", "interval_minutes", "only_while_working", "activities", "quiet", "anchors")


@route("GET", "/api/health")
def api_health(ctx, request):
    return ctx.health.overview()


@route("POST", "/api/health/programs")
def api_create_program(ctx, request):
    return ctx.health.create_program(_pick(request.body, *_PROGRAM_FIELDS))


@route("PATCH", "/api/health/programs/" + _ID)
def api_update_program(ctx, request):
    return ctx.health.update_program(request.match.group("id"), _pick(request.body, *_PROGRAM_FIELDS))


@route("DELETE", "/api/health/programs/" + _ID)
def api_delete_program(ctx, request):
    return ctx.health.delete_program(request.match.group("id"))


@route("POST", "/api/health/active")
def api_health_active(ctx, request):
    return ctx.health.set_active(request.body.get("program"))


@route("POST", "/api/health/default")
def api_health_default(ctx, request):
    return ctx.health.set_default(request.body.get("program"))


@route("POST", "/api/health/mute")
def api_health_mute(ctx, request):
    return ctx.health.mute(request.body.get("minutes"))


@route("POST", "/api/health/answer")
def api_health_answer(ctx, request):
    return ctx.health.answer(request.body.get("id"), request.body.get("action"))


@route("POST", "/api/health/test")
def api_health_test(ctx, request):
    return ctx.health.test_reminder()


_EDITABLE_SETTINGS = (
    "hotkey_primary",
    "hotkey_secondary",
    "sound",
    "toast",
    "reminder_sound",
    "open_browser_on_start",
    "min_entry_seconds",
    "long_running_hours",
    "language",
)
_LANGUAGE_CHOICES = (AUTO,) + LANGUAGES
_INT_RANGES = {"min_entry_seconds": (0, 300), "long_running_hours": (1, 24)}


def _shown_setting(key: str, value):
    """Eine von Hand in config.json eingetragene, unbekannte Sprache zeigt die Seite als «automatisch»."""
    if key == "language" and value not in _LANGUAGE_CHOICES:
        return AUTO
    return value


def _settings_payload(ctx: AppContext) -> dict:
    config = ctx.store.load_config()
    return {
        "settings": {key: _shown_setting(key, config[key]) for key in _EDITABLE_SETTINGS},
        # Die Sprache, die gerade gilt (bei «auto» die des Computers), und alle, die es gibt.
        "language": ctx.i18n.language,
        "languages": list(LANGUAGES),
        "hotkeys": ctx.hotkeys.status(),
        "data_dir": str(ctx.data_dir),
        "port": ctx.port,
        "version": __version__,
        "copyright": __copyright__,
        "license": __license__,
        "links": website_links(ctx.i18n.language),
    }


@route("GET", "/api/settings")
def api_settings(ctx, request):
    return _settings_payload(ctx)


@route("PATCH", "/api/settings")
def api_update_settings(ctx, request):
    with ctx.tracker.lock:
        config = ctx.store.load_config()
        for key in _EDITABLE_SETTINGS:
            if key not in request.body:
                continue
            value = request.body[key]
            if key.startswith("hotkey_"):
                if not isinstance(value, str):
                    raise ApiError(400, "invalid_input")
                value = value.strip()
                if value:
                    try:
                        value = parse_combo(value).label
                    except HotkeyError as exc:
                        raise ApiError(400, exc.code, combo=exc.text) from None
            elif key in _INT_RANGES:
                low, high = _INT_RANGES[key]
                if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
                    raise ApiError(400, "number_out_of_range", low=low, high=high)
            elif key == "language":
                if value not in _LANGUAGE_CHOICES:
                    raise ApiError(400, "invalid_input")
            elif not isinstance(value, bool):
                raise ApiError(400, "invalid_input")
            config[key] = value
        if config["hotkey_primary"] and config["hotkey_primary"] == config["hotkey_secondary"]:
            raise ApiError(400, "hotkey_duplicate")
        ctx.store.save_config(config)
        # Server und Programmfenster teilen sich die Texte: Der Wechsel gilt sofort für beide.
        language = resolve_language(config["language"])
        if language != ctx.i18n.language:
            ctx.i18n.set_language(language)
    if ctx.on_settings_changed:
        ctx.on_settings_changed(config)
    return _settings_payload(ctx)


@route("GET", "/api/notices")
def api_notices(ctx, request):
    return {"notices": ctx.tracker.list_notices()}


@route("POST", "/api/notices/" + _ID + "/dismiss")
def api_dismiss_notice(ctx, request):
    ctx.tracker.dismiss_notice(request.match.group("id"))
    return {"ok": True}


@route("POST", "/api/notices/" + _ID + "/resolve")
def api_resolve_notice(ctx, request):
    ctx.tracker.resolve_gap(request.match.group("id"), request.body.get("action"))
    return {"ok": True}


@route("POST", "/api/backup")
def api_backup(ctx, request):
    target = ctx.store.backup(ctx.tracker.clock.now(), manual=True)
    return {"file": target.name if target else None}


@route("POST", "/api/open-data-folder")
def api_open_data_folder(ctx, request):
    try:
        open_folder(ctx.data_dir)
    except Exception:
        log.exception("Datenordner konnte nicht geöffnet werden")
        raise ApiError(500, "open_failed") from None
    return {"ok": True}


@route("POST", "/api/quit")
def api_quit(ctx, request):
    if ctx.on_quit is None:
        raise ApiError(409, "quit_unavailable")
    # Kurz warten, damit diese Antwort den Browser noch erreicht.
    threading.Timer(0.3, ctx.on_quit).start()
    return {"ok": True}


def open_folder(path: Path) -> None:
    """Zeigt einen Ordner im Dateimanager des Betriebssystems."""
    if sys.platform == "win32":
        os.startfile(str(path))  # nur unter Windows vorhanden
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


# ----------------------------------------------------------------------
# Fehlermeldungen
# ----------------------------------------------------------------------

_TIME_PARAMS = ("start", "end", "from", "to")


def _readable(params: dict) -> dict:
    """Wandelt gespeicherte Zeitpunkte in eine lesbare Form um, z. B. 27.11.2026 08:00."""
    result = dict(params)
    for key in _TIME_PARAMS:
        value = result.get(key)
        if isinstance(value, str):
            try:
                result[key] = parse_iso(value).astimezone().strftime("%d.%m.%Y %H:%M")
            except ValueError:
                pass
    return result


def _error_body(ctx: AppContext, code: str, params: dict) -> dict:
    message = ctx.i18n.t("error." + code, **_readable(params))
    if message == "error." + code:
        message = ctx.i18n.t("error.unknown", code=code)
    return {"error": {"code": code, "message": message, "params": params}}


# ----------------------------------------------------------------------
# HTTP
# ----------------------------------------------------------------------


class _Handler(BaseHTTPRequestHandler):
    server_version = "PYT"
    sys_version = ""
    ctx: AppContext = None  # wird in create_server gesetzt

    def version_string(self):
        return "PYT"

    # Unter pythonw gibt es keine Konsole. Deshalb nie direkt nach stderr schreiben.
    def log_message(self, format, *args):  # noqa: A002 (Name von der Basisklasse vorgegeben)
        log.debug("%s", format % args)

    def do_GET(self):
        self._handle("GET")

    def do_HEAD(self):
        self._handle("HEAD")

    def do_POST(self):
        self._handle("POST")

    def do_PATCH(self):
        self._handle("PATCH")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")

    def do_OPTIONS(self):
        # Keine Freigabe für fremde Webseiten (kein CORS).
        self._plain(405, "Method Not Allowed")

    # ------------------------------------------------------------------

    def _handle(self, method: str) -> None:
        try:
            if not self._host_allowed():
                self._plain(403, "Forbidden")
                return
            parts = urlsplit(self.path)
            path = unquote(parts.path)
            if path.startswith("/api/"):
                self._handle_api(method, path, parts.query)
            elif method in ("GET", "HEAD"):
                self._handle_static(path)
            else:
                self._plain(405, "Method Not Allowed")
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass  # Der Browser hat die Verbindung geschlossen.
        except Exception:
            log.exception("Unerwarteter Fehler bei %s %s", method, self.path)
            try:
                self._json(500, _error_body(self.ctx, "internal", {}))
            except Exception:
                pass

    def _port(self) -> int:
        return self.server.server_address[1]

    def _host_allowed(self) -> bool:
        host = (self.headers.get("Host") or "").strip().lower()
        return host in (f"127.0.0.1:{self._port()}", f"localhost:{self._port()}")

    def _same_origin(self) -> bool:
        site = self.headers.get("Sec-Fetch-Site")
        if site and site.strip().lower() not in ("same-origin", "none"):
            return False
        origin = self.headers.get("Origin")
        if origin and origin.strip().lower() not in (
            f"http://127.0.0.1:{self._port()}",
            f"http://localhost:{self._port()}",
        ):
            return False
        return True

    def _read_body(self) -> dict:
        raw_length = self.headers.get("Content-Length")
        if not raw_length:
            return {}
        try:
            length = int(raw_length)
        except ValueError:
            raise ApiError(400, "invalid_input") from None
        if length < 0:
            raise ApiError(400, "invalid_input")
        if length > MAX_BODY_BYTES:
            raise ApiError(413, "too_large")
        if length == 0:
            return {}
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip().lower()
        if content_type != "application/json":
            raise ApiError(415, "invalid_input")
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            raise ApiError(400, "invalid_input") from None
        if not isinstance(data, dict):
            raise ApiError(400, "invalid_input")
        return data

    def _handle_api(self, method: str, path: str, query_text: str) -> None:
        ctx = self.ctx
        try:
            if not self._same_origin():
                raise ApiError(403, "forbidden")
            lookup = "GET" if method == "HEAD" else method
            if lookup != "GET" and self.headers.get("X-PYT-Request") != "1":
                raise ApiError(403, "forbidden")
            handler = None
            match = None
            path_known = False
            for route_method, regex, func in ROUTES:
                found = regex.match(path)
                if not found:
                    continue
                path_known = True
                if route_method == lookup:
                    handler, match = func, found
                    break
            if handler is None:
                raise ApiError(405 if path_known else 404, "method_not_allowed" if path_known else "not_found")
            query = {key: values[0] for key, values in parse_qs(query_text).items()}
            body = self._read_body() if lookup != "GET" else {}
            result = handler(ctx, Request(method, match, query, body))
        except ApiError as exc:
            self._json(exc.status, _error_body(ctx, exc.code, exc.params))
            return
        except TrackerError as exc:
            self._json(exc.status, _error_body(ctx, exc.code, exc.params))
            return
        except StorageError as exc:
            log.error("Speicherfehler: %s", exc)
            params = {"path": str(exc.path) if exc.path else "", "detail": exc.detail}
            self._json(500, _error_body(ctx, "storage_" + exc.code, params))
            return
        if isinstance(result, EventStream):
            try:
                self._stream_events(method)
            finally:
                ctx.close_stream()
        elif isinstance(result, Download):
            self._send(200, result.data, result.content_type, {
                "Content-Disposition": f'attachment; filename="{result.filename}"',
            })
        else:
            self._json(200, result)

    def _stream_events(self, method: str) -> None:
        """Hält die Verbindung offen und schreibt «changed», sobald sich der Stand ändert."""
        ctx = self.ctx
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        self.end_headers()
        if method == "HEAD":
            return
        shown = None
        quiet = 0.0
        prefix = f"retry: {EVENT_RETRY_MS}\n"
        while not ctx.stopping.is_set() and not self._client_gone():
            mark = ctx.change_mark()
            if mark != shown:
                self._write_event(f"{prefix}event: changed\ndata: {json.dumps(mark)}\n\n")
                shown, quiet, prefix = mark, 0.0, ""
            elif quiet >= EVENT_PING_SECONDS:
                self._write_event(": ping\n\n")
                quiet = 0.0
            ctx.stopping.wait(EVENT_CHECK_SECONDS)
            quiet += EVENT_CHECK_SECONDS

    def _client_gone(self) -> bool:
        """True, wenn der Browser die Verbindung geschlossen hat (Tab zu). Ohne diese Prüfung fiele das
        erst beim nächsten Lebenszeichen auf, und die Verbindung belegte so lange einen Platz."""
        try:
            readable, _, _ = select.select([self.connection], [], [], 0)
            if not readable:
                return False
            return self.connection.recv(1, socket.MSG_PEEK) == b""
        except (OSError, ValueError):
            return True

    def _write_event(self, text: str) -> None:
        self.wfile.write(text.encode("utf-8"))
        self.wfile.flush()

    def _handle_static(self, path: str) -> None:
        if path == "/":
            path = "/index.html"
        relative = path.lstrip("/")
        segments = relative.split("/")
        unsafe = (
            not relative
            or any(char in relative for char in ("\\", ":", "\x00"))
            or any(segment in ("", ".", "..") or segment.startswith(".") for segment in segments)
        )
        if unsafe:
            self._plain(404, "Not Found")
            return
        target = self.ctx.web_dir.joinpath(*segments)
        content_type = MIME_TYPES.get(target.suffix.lower())
        if content_type is None or not target.is_file():
            self._plain(404, "Not Found")
            return
        if self.ctx.web_dir.resolve() not in target.resolve().parents:
            self._plain(404, "Not Found")
            return
        headers = {}
        if target.suffix.lower() == ".html":
            headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
            headers["X-Frame-Options"] = "DENY"
            headers["Referrer-Policy"] = "no-referrer"
        self._send(200, target.read_bytes(), content_type, headers)

    # ------------------------------------------------------------------

    def _send(self, status: int, data: bytes, content_type: str, extra: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        # Nichts zwischenspeichern: Nach einem Update zeigt der Browser sofort die neue Fassung.
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        for name, value in (extra or {}).items():
            self.send_header(name, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _json(self, status: int, payload) -> None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send(status, data, "application/json; charset=utf-8")

    def _plain(self, status: int, text: str) -> None:
        self._send(status, text.encode("utf-8"), "text/plain; charset=utf-8")


class PytHttpServer(ThreadingHTTPServer):
    daemon_threads = True
    # Diese Einstellung (SO_REUSEADDR) bedeutet je nach Betriebssystem etwas anderes.
    # Linux und macOS: Der Port ist nach einem Neustart sofort wieder frei, ein
    # zweites Programm kann ihn trotzdem nicht gleichzeitig belegen.
    # Windows: Zwei Programme könnten denselben Port gleichzeitig belegen. Das darf
    # nicht passieren, sonst liefen zwei PYT nebeneinander. Ohne die Einstellung
    # lehnt Windows das zweite Programm ab und gibt den Port nach dem Beenden
    # sofort wieder frei.
    allow_reuse_address = os.name != "nt"
    # SO_REUSEPORT liesse zwei Programme denselben Port teilen. Hier ausdrücklich
    # ausgeschaltet, damit keine Python-Version das als Vorgabe einschalten kann.
    allow_reuse_port = False

    def shutdown(self):
        # Offene Verbindungen für Sofortmeldungen beenden; sonst wartet server_close() auf sie.
        self._stop_streams()
        super().shutdown()

    def server_close(self):
        self._stop_streams()
        super().server_close()

    def _stop_streams(self):
        ctx = getattr(self.RequestHandlerClass, "ctx", None)
        if ctx is not None:
            ctx.stopping.set()

    def server_bind(self):
        # Bewusst nicht HTTPServer.server_bind: Das fragt den Rechnernamen ab
        # und kann dadurch den Start um Sekunden verzögern.
        socketserver.TCPServer.server_bind(self)
        self.server_name = HOST
        self.server_port = self.server_address[1]

    def handle_error(self, request, client_address):
        log.exception("Fehler bei einer Anfrage von %s", client_address)


class AlreadyRunning(Exception):
    """PYT läuft bereits. port ist der Port der laufenden Instanz."""

    def __init__(self, port: int):
        super().__init__(f"PYT läuft bereits auf Port {port}")
        self.port = port


def is_pyt_instance(port: int, timeout: float = 1.5) -> bool:
    """Prüft, ob auf dem Port ein PYT antwortet."""
    connection = http.client.HTTPConnection(HOST, port, timeout=timeout)
    try:
        connection.request("GET", "/api/ping")
        response = connection.getresponse()
        data = json.loads(response.read().decode("utf-8"))
        return response.status == 200 and isinstance(data, dict) and data.get("app") == APP_NAME
    except Exception:
        return False
    finally:
        connection.close()


def stop_running_instance(port: int, wait_seconds: float = 15.0) -> bool:
    """Bittet ein laufendes PYT, sich zu beenden, und wartet, bis es nicht mehr antwortet.

    Das braucht der Installer: Solange PYT läuft, lassen sich seine Dateien nicht ersetzen.
    PYT stempelt dabei aus wie bei «Beenden» im Programmfenster.
    Gibt True zurück, wenn danach kein PYT mehr läuft – auch wenn vorher keines lief.
    """
    found = [candidate for candidate in range(port, port + PORT_ATTEMPTS) if is_pyt_instance(candidate, timeout=0.5)]
    for candidate in found:
        connection = http.client.HTTPConnection(HOST, candidate, timeout=3)
        try:
            connection.request(
                "POST", "/api/quit", body=b"{}",
                headers={"Content-Type": "application/json", "X-PYT-Request": "1"},
            )
            connection.getresponse().read()
        except Exception:
            log.debug("Beenden auf Port %s nicht bestätigt", candidate, exc_info=True)
        finally:
            connection.close()
    deadline = time.monotonic() + wait_seconds
    while found and time.monotonic() < deadline:
        if not any(is_pyt_instance(candidate, timeout=0.3) for candidate in found):
            return True
        time.sleep(0.2)
    return not found


def create_server(ctx: AppContext, port: int) -> PytHttpServer:
    """Belegt den gewünschten Port oder, falls ein fremdes Programm ihn benutzt, einen der folgenden.

    Antwortet auf einem belegten Port bereits ein PYT, wird AlreadyRunning
    ausgelöst: Es soll nie zwei Uhren nebeneinander geben.
    """
    last_error = None
    for candidate in range(port, port + PORT_ATTEMPTS):
        handler = type("PytHandler", (_Handler,), {"ctx": ctx})
        try:
            server = PytHttpServer((HOST, candidate), handler)
        except OSError as exc:
            if is_pyt_instance(candidate):
                raise AlreadyRunning(candidate) from None
            last_error = exc
            log.info("Port %s ist von einem anderen Programm belegt (%s)", candidate, exc)
            continue
        ctx.port = server.server_address[1]
        ctx.stopping.clear()
        return server
    raise last_error
