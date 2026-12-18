"""Tests für den lokalen Webserver: Schnittstelle, Dateien, Schutz gegen fremde Webseiten."""

from __future__ import annotations

import http.client
import json
import os
import threading
import time
from unittest import mock

from .helpers import ROOT, TrackerCase

from pyt.hotkey import HotkeyManager
from pyt.i18n import I18n
from pyt.links import website_links
from pyt import server as server_module
from pyt.server import AlreadyRunning, AppContext, create_server, is_pyt_instance, stop_running_instance

WEB_DIR = ROOT / "web"


class ServerCase(TrackerCase):
    START = "2026-11-27T12:00:00"

    def setUp(self):
        super().setUp()
        self.web_dir = self.data_dir / "web"
        (self.web_dir / "js").mkdir(parents=True)
        (self.web_dir / "index.html").write_text("<!doctype html><title>PYT</title>", encoding="utf-8")
        (self.web_dir / "js" / "app.js").write_text("export const x = 1;", encoding="utf-8")
        (self.web_dir / "geheim.exe").write_text("x", encoding="utf-8")
        (self.data_dir / "ausserhalb.json").write_text('{"geheim": true}', encoding="utf-8")

        self.hotkeys = HotkeyManager(lambda name: None, supported=False)
        self.ctx = AppContext(
            self.tracker, self.store, I18n(WEB_DIR / "lang"), self.hotkeys, self.web_dir, self.data_dir
        )
        self.server = create_server(self.ctx, 0)
        self.port = self.ctx.port
        thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        self.addCleanup(self._stop_server, thread)

    def _stop_server(self, thread):
        self.server.shutdown()
        self.server.server_close()
        thread.join(timeout=5)

    def call(self, method, path, body=None, headers=None, raw=False):
        """Schickt eine Anfrage so, wie die Weboberfläche es tut."""
        send = {"Host": f"127.0.0.1:{self.port}"}
        if method not in ("GET", "HEAD"):
            send["X-PYT-Request"] = "1"
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            send["Content-Type"] = "application/json"
        send.update(headers or {})
        send = {key: value for key, value in send.items() if value is not None}
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.putrequest(method, path, skip_host=True)
            for key, value in send.items():
                connection.putheader(key, value)
            if data is not None:
                connection.putheader("Content-Length", str(len(data)))
            connection.endheaders(data)
            response = connection.getresponse()
            payload = response.read()
        finally:
            connection.close()
        if raw:
            return response, payload
        text = payload.decode("utf-8")
        return response.status, (json.loads(text) if text.startswith(("{", "[")) else text)


class ApiTests(ServerCase):
    def test_ping_and_status(self):
        status, data = self.call("GET", "/api/ping")
        self.assertEqual((status, data["app"]), (200, "PYT"))
        self.assertEqual(data["language"], "de")  # damit lädt die Seite ihre Texte in der richtigen Sprache
        # Die Verweise auf die Webseite von PYT kommen von hier; abgerufen wird dabei nichts.
        self.assertEqual(data["links"], website_links("de"))
        status, data = self.call("GET", "/api/status")
        self.assertEqual(status, 200)
        self.assertIsNone(data["running"])
        self.assertIn("hotkeys", data)
        self.assertIn("version", data)

    def test_punch_flow(self):
        _, project = self.call("POST", "/api/projects", {"name": "Deutsch 2a"})
        status, data = self.call("POST", "/api/start", {"project": project["id"]})
        self.assertEqual(status, 200)
        self.assertEqual(data["running"]["project"], project["id"])

        status, data = self.call("PATCH", "/api/running", {"comment": "Aufsätze"})
        self.assertEqual(data["running"]["comment"], "Aufsätze")

        self.clock.advance(minutes=30)
        status, data = self.call("POST", "/api/toggle")
        self.assertIsNone(data["running"])
        self.assertEqual(data["today"]["seconds"], 1800)

        status, data = self.call("GET", "/api/entries?from=2026-11-27&to=2026-11-27")
        self.assertEqual(len(data["entries"]), 1)
        self.assertEqual(data["entries"][0]["comment"], "Aufsätze")

        status, data = self.call("POST", "/api/toggle")  # nimmt das letzte Projekt wieder auf
        self.assertEqual(data["running"]["project"], project["id"])

    def test_entry_crud(self):
        status, entry = self.call("POST", "/api/entries", {
            "start": "2026-11-27T08:00", "end": "2026-11-27T09:00", "comment": "Vorbereitung",
        })
        self.assertEqual(status, 200)
        status, changed = self.call("PATCH", f"/api/entries/{entry['id']}", {"end": "2026-11-27T09:30"})
        self.assertEqual(status, 200)
        self.assertTrue(changed["end"].startswith("2026-11-27T09:30:00"))
        status, _ = self.call("DELETE", f"/api/entries/{entry['id']}")
        self.assertEqual(status, 200)
        status, data = self.call("DELETE", f"/api/entries/{entry['id']}")
        self.assertEqual(status, 404)
        self.assertEqual(data["error"]["code"], "entry_not_found")

    def test_error_has_readable_german_message(self):
        self.call("POST", "/api/entries", {"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        status, data = self.call("POST", "/api/entries", {"start": "2026-11-27T08:30", "end": "2026-11-27T09:30"})
        self.assertEqual(status, 409)
        self.assertEqual(data["error"]["code"], "overlap")
        self.assertEqual(data["error"]["message"],
                         "Überschneidet sich mit dem Abschnitt von 27.11.2026 08:00 bis 27.11.2026 09:00.")

    def test_projects_with_usage(self):
        _, project = self.call("POST", "/api/projects", {"name": "NMG"})
        self.call("POST", "/api/entries", {
            "start": "2026-11-27T08:00", "end": "2026-11-27T09:00", "project": project["id"],
        })
        status, data = self.call("GET", "/api/projects?usage=1")
        self.assertEqual(data["projects"][0]["count"], 1)
        status, data = self.call("DELETE", f"/api/projects/{project['id']}")
        self.assertEqual((status, data["error"]["code"]), (409, "project_in_use"))
        status, data = self.call("PATCH", f"/api/projects/{project['id']}", {"archived": True})
        self.assertTrue(data["archived"])

    def test_report_and_csv_export(self):
        self.call("POST", "/api/entries", {"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        status, data = self.call("GET", "/api/report?from=2026-11-23&to=2026-11-29")
        self.assertEqual(data["seconds"], 3600)
        response, payload = self.call("GET", "/api/export.csv?from=2026-11-23&to=2026-11-29", raw=True)
        self.assertEqual(response.status, 200)
        self.assertTrue(response.getheader("Content-Type").startswith("text/csv"))
        self.assertIn("pyt-export_2026-11-23_2026-11-29.csv", response.getheader("Content-Disposition"))
        # Das Trennzeichen richtet sich unter Windows nach den Regionseinstellungen des Computers.
        mark = server_module.list_separator("de")
        self.assertIn(mark.join(["2026-11-27", "08:00:00", "09:00:00", "1:00:00", "60", "Allgemein", ""]),
                      payload.decode("utf-8-sig"))

    def test_csv_export_follows_language_and_region(self):
        self.call("POST", "/api/entries", {"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        path = "/api/export.csv?from=2026-11-23&to=2026-11-29"
        with mock.patch.object(server_module, "list_separator", return_value=";") as asked:
            text = self.call("GET", path, raw=True)[1].decode("utf-8-sig")
            asked.assert_called_once_with("de")
        self.assertTrue(text.startswith("Datum;Start;Ende;Dauer;Minuten;Projekt;Kommentar;Arbeitgeber\r\n"), text)
        self.call("PATCH", "/api/settings", {"language": "en"})
        with mock.patch.object(server_module, "list_separator", return_value=",") as asked:
            text = self.call("GET", path, raw=True)[1].decode("utf-8-sig")
            asked.assert_called_once_with("en")
        self.assertTrue(text.startswith("Date,Start,End,Duration,Minutes,Project,Comment,Employer\r\n"), text)
        self.assertIn("2026-11-27,08:00:00,09:00:00,1:00:00,60,General,", text)

    def test_invalid_dates_and_unknown_paths(self):
        status, data = self.call("GET", "/api/entries?from=gestern&to=heute")
        self.assertEqual((status, data["error"]["code"]), (400, "invalid_date"))
        status, data = self.call("GET", "/api/gibtesnicht")
        self.assertEqual((status, data["error"]["code"]), (404, "not_found"))
        status, data = self.call("DELETE", "/api/status")
        self.assertEqual((status, data["error"]["code"]), (405, "method_not_allowed"))

    def test_body_must_be_json_object(self):
        status, data = self.call("POST", "/api/start", headers={"Content-Type": "text/plain", "Content-Length": None})
        self.assertEqual(status, 200)  # ohne Inhalt ist das zulässig: allgemein einstempeln
        response, payload = self.call("POST", "/api/projects", raw=True,
                                      headers={"Content-Type": "application/json"}, body=["keine", "Liste"])
        self.assertEqual(response.status, 400)

    def test_settings_roundtrip_and_validation(self):
        status, data = self.call("GET", "/api/settings")
        self.assertEqual(data["settings"]["hotkey_primary"], "F13")
        self.assertEqual(data["data_dir"], str(self.data_dir))
        # «Über PYT» zeigt Urheber und Lizenz.
        self.assertEqual((data["copyright"], data["license"]), ("© 2026 Adrian Regez", "MIT"))

        changed = []
        self.ctx.on_settings_changed = changed.append
        status, data = self.call("PATCH", "/api/settings", {"hotkey_secondary": "strg + alt + p", "sound": False})
        self.assertEqual(status, 200)
        self.assertEqual(data["settings"]["hotkey_secondary"], "Ctrl+Alt+P")
        self.assertIs(data["settings"]["sound"], False)
        self.assertEqual(len(changed), 1)

        for body, code in (
            ({"hotkey_primary": "P"}, "hotkey_needs_modifier"),
            ({"hotkey_primary": "Ctrl+Quatsch"}, "hotkey_invalid"),
            ({"hotkey_primary": "Ctrl+Alt+P"}, "hotkey_duplicate"),
            ({"min_entry_seconds": 9999}, "number_out_of_range"),
            ({"sound": "ja"}, "invalid_input"),
        ):
            status, data = self.call("PATCH", "/api/settings", body)
            self.assertEqual((status, data["error"]["code"]), (400, code), body)
        # Nach den abgelehnten Änderungen steht noch der alte Wert in der Datei.
        self.assertEqual(self.store.load_config()["hotkey_primary"], "F13")

    def test_language_can_be_switched_while_running(self):
        status, data = self.call("GET", "/api/settings")
        # Vorgabe ist die Sprache des Computers; dieser Test-Server wurde auf Deutsch gestartet.
        self.assertEqual((data["settings"]["language"], data["language"], data["languages"]), ("auto", "de", ["de", "en"]))
        self.assertEqual(self.call("GET", "/api/status")[1]["language"], "de")
        mark_before = self.ctx.change_mark()

        changed = []
        self.ctx.on_settings_changed = changed.append
        status, data = self.call("PATCH", "/api/settings", {"language": "en"})
        self.assertEqual((status, data["settings"]["language"], data["language"]), (200, "en", "en"))
        self.assertEqual(self.store.load_config()["language"], "en")
        self.assertEqual(len(changed), 1)  # so erfährt das Programmfenster davon
        # Ab sofort antwortet der Server englisch, auch mit Fehlermeldungen …
        self.assertEqual(self.call("GET", "/api/ping")[1]["language"], "en")
        self.assertEqual(self.call("GET", "/api/ping")[1]["links"], website_links("en"))
        self.assertEqual(self.call("GET", "/api/settings")[1]["links"], website_links("en"))
        self.assertEqual(self.call("GET", "/api/status")[1]["language"], "en")
        status, data = self.call("GET", "/api/entries?from=gestern&to=heute")
        self.assertEqual(data["error"]["message"], "The date is missing or invalid.")
        # … und die offenen Tabs merken es an der geänderten Marke.
        self.assertEqual(mark_before["lang"], "de")
        self.assertEqual(self.ctx.change_mark()["lang"], "en")

        status, data = self.call("PATCH", "/api/settings", {"language": "de"})
        self.assertEqual((data["settings"]["language"], data["language"]), ("de", "de"))
        self.assertEqual(self.call("GET", "/api/entries?from=gestern&to=heute")[1]["error"]["message"],
                         "Das Datum fehlt oder ist ungültig.")

    def test_automatic_language_follows_the_computer(self):
        self.call("PATCH", "/api/settings", {"language": "en"})
        with mock.patch.object(server_module, "resolve_language", return_value="de") as resolve:
            status, data = self.call("PATCH", "/api/settings", {"language": "auto"})
            resolve.assert_called_once_with("auto")
        self.assertEqual((data["settings"]["language"], data["language"]), ("auto", "de"))

    def test_unknown_language_is_refused(self):
        for value in ("fr", "", "DE", 7, None, True):
            status, data = self.call("PATCH", "/api/settings", {"language": value})
            self.assertEqual((status, data["error"]["code"]), (400, "invalid_input"), value)
        self.assertEqual(self.store.load_config()["language"], "auto")
        self.assertEqual(self.ctx.i18n.language, "de")

    def test_unknown_language_in_the_settings_file_is_shown_as_automatic(self):
        config = self.store.load_config()
        config["language"] = "klingonisch"
        self.store.save_config(config)
        self.assertEqual(self.call("GET", "/api/settings")[1]["settings"]["language"], "auto")

    def test_reminder_sound_can_be_switched_off(self):
        self.assertIs(self.call("GET", "/api/settings")[1]["settings"]["reminder_sound"], True)
        status, data = self.call("PATCH", "/api/settings", {"reminder_sound": False})
        self.assertEqual((status, data["settings"]["reminder_sound"]), (200, False))
        self.assertIs(self.store.load_config()["reminder_sound"], False)
        status, data = self.call("PATCH", "/api/settings", {"reminder_sound": "leise"})
        self.assertEqual((status, data["error"]["code"]), (400, "invalid_input"))

    def test_port_cannot_be_changed_through_the_api(self):
        self.call("PATCH", "/api/settings", {"port": 80})
        self.assertEqual(self.store.load_config()["port"], 16252)

    def test_notices_and_gap_resolution(self):
        self.clock.set("2026-11-27T08:00:00")
        self.call("POST", "/api/start", {})
        self.work(60)
        self.clock.set("2026-11-27T10:30:00")
        self.tracker.heartbeat()
        status, data = self.call("GET", "/api/notices")
        notice = data["notices"][0]
        self.assertEqual(notice["type"], "gap")
        status, _ = self.call("POST", f"/api/notices/{notice['id']}/resolve", {"action": "cut"})
        self.assertEqual(status, 200)
        status, data = self.call("GET", "/api/status")
        self.assertEqual(data["notices"], 0)
        self.assertEqual(data["today"]["seconds"], 3600)

    def test_search_through_the_interface(self):
        self.call("POST", "/api/entries", {"start": "2026-11-27T08:00", "end": "2026-11-27T09:00", "comment": "Zeugnisse schreiben"})
        self.call("POST", "/api/entries", {"start": "2026-11-27T09:00", "end": "2026-11-27T10:00", "comment": "Ablage"})
        status, data = self.call("GET", "/api/search?q=ZEUGNIS")
        self.assertEqual((status, data["total"], data["entries"][0]["comment"]), (200, 1, "Zeugnisse schreiben"))
        # Abschnitte ohne Projekt heissen in der Oberfläche «Allgemein» und sind so auch zu finden.
        status, data = self.call("GET", "/api/search?q=allgemein+ablage")
        self.assertEqual((status, data["total"]), (200, 1))
        status, data = self.call("GET", "/api/search?q=")
        self.assertEqual((status, data["error"]["code"]), (400, "search_empty"))
        self.assertIn("Suchwort", data["error"]["message"])

    def test_day_programs_through_the_interface(self):
        status, data = self.call("GET", "/api/health")
        self.assertEqual((status, data["programs"], data["active"], data["pending"]), (200, [], None, None))
        program = {"name": "Bürotag", "interval_minutes": 30, "activities": ["Hampelmann"],
                   "quiet": [{"from": "12:30", "to": "13:00", "label": "Mittag"}],
                   "anchors": [{"time": "16:00", "label": "Mails checken"}]}
        status, data = self.call("POST", "/api/health/programs", program)
        self.assertEqual(status, 200)
        program_id = data["programs"][0]["id"]
        status, data = self.call("POST", "/api/health/programs", program)
        self.assertEqual((status, data["error"]["code"]), (409, "program_name_exists"))
        self.assertIn("Bürotag", data["error"]["message"])

        status, data = self.call("PATCH", f"/api/health/programs/{program_id}", dict(program, interval_minutes=45))
        self.assertEqual((status, data["programs"][0]["interval_minutes"]), (200, 45))
        status, data = self.call("POST", "/api/health/default", {"program": program_id})
        self.assertEqual((status, data["default"]), (200, program_id))
        status, data = self.call("POST", "/api/health/active", {"program": program_id})
        self.assertEqual((status, data["active"], data["next_move_seconds"]), (200, program_id, 45 * 60))
        self.assertEqual(self.call("GET", "/api/status")[1]["health"]["active"], program_id)

        status, data = self.call("POST", "/api/health/test")
        reminder = data["pending"]
        self.assertEqual((status, reminder["text"], reminder["test"]), (200, "Hampelmann", True))
        self.assertEqual(self.call("GET", "/api/status")[1]["health"]["pending"]["id"], reminder["id"])
        status, data = self.call("POST", "/api/health/answer", {"id": reminder["id"], "action": "done"})
        self.assertEqual((status, data["pending"]), (200, None))
        status, data = self.call("POST", "/api/health/answer", {"id": reminder["id"], "action": "done"})
        self.assertEqual((status, data["error"]["code"]), (409, "reminder_gone"))

        status, data = self.call("POST", "/api/health/mute", {"minutes": 30})
        self.assertEqual((status, data["muted_until"][:16]), (200, "2026-11-27T12:30"))
        status, data = self.call("POST", "/api/health/mute", {"minutes": 0})
        self.assertIsNone(data["muted_until"])

        status, data = self.call("DELETE", f"/api/health/programs/{program_id}")
        self.assertEqual((status, data["programs"], data["default"], data["active"]), (200, [], None, None))
        status, data = self.call("DELETE", f"/api/health/programs/{program_id}")
        self.assertEqual((status, data["error"]["code"]), (404, "program_not_found"))

    def test_quit_from_browser(self):
        status, data = self.call("POST", "/api/quit")
        self.assertEqual((status, data["error"]["code"]), (409, "quit_unavailable"))
        asked = threading.Event()
        self.ctx.on_quit = asked.set
        status, _ = self.call("POST", "/api/quit")
        self.assertEqual(status, 200)
        self.assertTrue(asked.wait(timeout=3))

    def test_status_reports_window_state(self):
        self.assertEqual(self.call("GET", "/api/status")[1]["window"], "off")
        self.ctx.window_state = "failed"
        self.assertEqual(self.call("GET", "/api/status")[1]["window"], "failed")

    def test_manual_backup(self):
        self.call("POST", "/api/projects", {"name": "P"})
        status, data = self.call("POST", "/api/backup")
        self.assertEqual(status, 200)
        self.assertTrue((self.store.backup_dir / data["file"]).exists())

    def test_storage_error_is_reported_with_file_name(self):
        path = self.store.month_path("2026-11")
        path.write_text("{ kaputt", encoding="utf-8")
        with self.assertLogs("pyt.server", level="ERROR"):
            status, data = self.call("GET", "/api/entries?from=2026-11-27&to=2026-11-27")
        self.assertEqual(status, 500)
        self.assertEqual(data["error"]["code"], "storage_corrupt")
        self.assertIn("2026-11.json", data["error"]["message"])


class EventStreamTests(ServerCase):
    """Sofortmeldungen: Die Seite erfährt jede Änderung, ohne nachfragen zu müssen."""

    def open_stream(self, host=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        self.addCleanup(connection.close)
        connection.putrequest("GET", "/api/events", skip_host=True)
        connection.putheader("Host", host or f"127.0.0.1:{self.port}")
        connection.endheaders()
        return connection.getresponse()

    def next_event(self, response) -> dict:
        """Liest bis zur nächsten Meldung «changed»; Lebenszeichen werden übersprungen."""
        fields = {}
        while True:
            line = response.readline()
            if not line:
                raise EOFError("Verbindung beendet")
            line = line.decode("utf-8").rstrip("\n")
            if line == "":
                if fields.get("event") == "changed":
                    return {"event": "changed", "data": json.loads(fields["data"]), "retry": fields.get("retry")}
                fields = {}
                continue
            if line.startswith(":"):
                continue
            name, _, value = line.partition(": ")
            fields[name] = value

    def test_stream_starts_with_the_current_state_and_tells_the_browser_when_to_retry(self):
        response = self.open_stream()
        self.assertEqual(response.status, 200)
        self.assertEqual(response.getheader("Content-Type"), "text/event-stream; charset=utf-8")
        self.assertEqual(response.getheader("Cache-Control"), "no-store")
        first = self.next_event(response)
        self.assertEqual(first["data"]["session"], self.tracker.session)
        self.assertEqual(first["data"]["rev"], self.tracker.rev)
        self.assertEqual(first["retry"], str(server_module.EVENT_RETRY_MS))

    def test_stamping_is_announced_at_once(self):
        response = self.open_stream()
        first = self.next_event(response)
        started = time.monotonic()
        self.tracker.start(None, source="hotkey")   # wie mit dem Pedal: nicht über die Seite
        second = self.next_event(response)
        self.assertLess(time.monotonic() - started, 2.0)
        self.assertGreater(second["data"]["rev"], first["data"]["rev"])
        self.tracker.stop(source="hotkey")
        third = self.next_event(response)
        self.assertGreater(third["data"]["rev"], second["data"]["rev"])

    def test_reminders_are_announced_too(self):
        response = self.open_stream()
        first = self.next_event(response)
        self.ctx.health.rev += 1   # so zählt der Erinnerungsdienst jede Änderung
        second = self.next_event(response)
        self.assertEqual(second["data"]["health"], first["data"]["health"] + 1)

    def test_stopping_the_server_ends_the_stream_at_once(self):
        response = self.open_stream()
        self.next_event(response)
        started = time.monotonic()
        self.server.shutdown()
        self.server.server_close()
        self.assertLess(time.monotonic() - started, 3.0, "Beenden darf nicht auf offene Verbindungen warten")
        with self.assertRaises(EOFError):
            self.next_event(response)

    def test_foreign_host_gets_no_stream(self):
        response = self.open_stream(host="evil.example:80")
        self.assertEqual(response.status, 403)

    def test_too_many_streams_are_refused(self):
        original = server_module.EVENT_STREAM_LIMIT
        server_module.EVENT_STREAM_LIMIT = 2
        self.addCleanup(setattr, server_module, "EVENT_STREAM_LIMIT", original)
        streams = [self.open_stream() for _ in range(2)]
        for response in streams:
            self.next_event(response)
        status, body = self.call("GET", "/api/events")
        self.assertEqual(status, 503)
        self.assertEqual(body["error"]["code"], "busy")
        self.assertIn("Tabs", body["error"]["message"])
        # Schliesst eine Verbindung, ist wieder Platz.
        streams[0].close()
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            response = self.open_stream()
            if response.status == 200:
                break
            response.read()
            time.sleep(0.1)
        self.assertEqual(response.status, 200)


class ProtectionTests(ServerCase):
    def test_foreign_host_header_is_refused(self):
        # DNS-Rebinding: Eine fremde Adresse zeigt auf 127.0.0.1.
        status, _ = self.call("GET", "/api/status", headers={"Host": "boese.example:%d" % self.port})
        self.assertEqual(status, 403)
        status, _ = self.call("GET", "/", headers={"Host": "boese.example"})
        self.assertEqual(status, 403)
        status, _ = self.call("GET", "/api/status", headers={"Host": None})
        self.assertEqual(status, 403)

    def test_localhost_name_is_accepted(self):
        status, _ = self.call("GET", "/api/ping", headers={"Host": f"localhost:{self.port}"})
        self.assertEqual(status, 200)

    def test_request_from_foreign_website_is_refused(self):
        for headers in (
            {"Origin": "https://boese.example"},
            {"Origin": "null"},
            {"Sec-Fetch-Site": "cross-site"},
            {"Sec-Fetch-Site": "same-site"},
            {"Origin": f"http://localhost:{self.port + 1}"},
        ):
            status, data = self.call("POST", "/api/toggle", headers=headers)
            self.assertEqual((status, data["error"]["code"]), (403, "forbidden"), headers)
            status, _ = self.call("GET", "/api/entries?from=2026-11-27&to=2026-11-27", headers=headers)
            self.assertEqual(status, 403, headers)
        self.assertIsNone(self.tracker.status()["running"])

    def test_own_origin_is_accepted(self):
        status, _ = self.call("POST", "/api/toggle", headers={
            "Origin": f"http://127.0.0.1:{self.port}", "Sec-Fetch-Site": "same-origin",
        })
        self.assertEqual(status, 200)

    def test_changing_requests_need_marker_header(self):
        status, data = self.call("POST", "/api/toggle", headers={"X-PYT-Request": None})
        self.assertEqual((status, data["error"]["code"]), (403, "forbidden"))
        self.assertIsNone(self.tracker.status()["running"])

    def test_no_cors_permission_is_given(self):
        response, _ = self.call("GET", "/api/status", raw=True)
        self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))
        response, _ = self.call("OPTIONS", "/api/toggle", raw=True, headers={"X-PYT-Request": None})
        self.assertEqual(response.status, 405)
        self.assertIsNone(response.getheader("Access-Control-Allow-Origin"))

    def test_oversized_body_is_refused(self):
        status, data = self.call("POST", "/api/projects", headers={
            "Content-Type": "application/json", "Content-Length": "5000000",
        })
        self.assertEqual((status, data["error"]["code"]), (413, "too_large"))


class StaticFileTests(ServerCase):
    def test_index_is_served_with_strict_policy(self):
        response, payload = self.call("GET", "/", raw=True)
        self.assertEqual(response.status, 200)
        self.assertIn(b"<title>PYT</title>", payload)
        policy = response.getheader("Content-Security-Policy")
        self.assertIn("default-src 'none'", policy)
        self.assertIn("connect-src 'self'", policy)
        self.assertNotIn("http", policy)  # keine fremde Adresse freigegeben
        self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.getheader("Cache-Control"), "no-store")

    def test_script_has_javascript_type(self):
        response, _ = self.call("GET", "/js/app.js", raw=True)
        self.assertEqual(response.status, 200)
        self.assertTrue(response.getheader("Content-Type").startswith("text/javascript"))

    def test_head_request_has_no_body(self):
        response, payload = self.call("HEAD", "/", raw=True)
        self.assertEqual(response.status, 200)
        self.assertEqual(payload, b"")

    def test_paths_outside_web_folder_are_not_served(self):
        for path in (
            "/../ausserhalb.json",
            "/%2e%2e/ausserhalb.json",
            "/js/../../ausserhalb.json",
            "/..%5causserhalb.json",
            "/js/..%2f..%2fausserhalb.json",
            "//ausserhalb.json",
            "/.versteckt",
            "/C:/Windows/win.ini",
            "/index.html%00.png",
        ):
            status, _ = self.call("GET", path)
            self.assertEqual(status, 404, path)

    def test_unknown_file_types_are_not_served(self):
        status, _ = self.call("GET", "/geheim.exe")
        self.assertEqual(status, 404)
        status, _ = self.call("GET", "/js")
        self.assertEqual(status, 404)

    def test_static_files_cannot_be_changed(self):
        status, _ = self.call("POST", "/index.html", {"x": 1})
        self.assertEqual(status, 405)


class SingleInstanceTests(ServerCase):
    def test_port_is_never_shared(self):
        # Diese Einstellungen entscheiden, ob zwei Programme denselben Port belegen dürfen.
        self.assertIs(type(self.server).allow_reuse_port, False)
        if os.name == "nt":
            self.assertIs(type(self.server).allow_reuse_address, False)

    def test_second_start_detects_running_instance(self):
        self.assertTrue(is_pyt_instance(self.port))
        other = AppContext(self.tracker, self.store, self.ctx.i18n, self.hotkeys, self.web_dir, self.data_dir)
        with self.assertRaises(AlreadyRunning) as raised:
            create_server(other, self.port)
        self.assertEqual(raised.exception.port, self.port)

    def test_running_instance_can_be_asked_to_stop(self):
        # So beendet der Installer ein laufendes PYT, bevor er dessen Dateien ersetzt.
        asked = []

        def quit_now():
            asked.append(True)

            def stop():
                self.server.shutdown()
                self.server.server_close()

            threading.Thread(target=stop, daemon=True).start()

        self.ctx.on_quit = quit_now
        self.assertTrue(stop_running_instance(self.port, wait_seconds=5))
        self.assertEqual(asked, [True])
        self.assertFalse(is_pyt_instance(self.port, timeout=0.3))

    def test_stopping_reports_an_instance_that_keeps_running(self):
        self.ctx.on_quit = lambda: None  # stellt sich taub
        self.assertFalse(stop_running_instance(self.port, wait_seconds=0.6))

    def test_stopping_is_fine_when_nothing_runs(self):
        import socket
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        free = probe.getsockname()[1]
        probe.close()
        if any(is_pyt_instance(candidate, timeout=0.2) for candidate in range(free, free + 10)):
            self.skipTest("in diesem Bereich läuft gerade ein PYT")
        self.assertTrue(stop_running_instance(free, wait_seconds=0.5))

    def test_port_used_by_another_program_is_skipped(self):
        import socket
        blocker = socket.socket()
        self.addCleanup(blocker.close)
        blocker.bind(("127.0.0.1", 0))
        blocker.listen(1)
        busy = blocker.getsockname()[1]
        self.assertFalse(is_pyt_instance(busy, timeout=0.3))
        other = AppContext(self.tracker, self.store, self.ctx.i18n, self.hotkeys, self.web_dir, self.data_dir)
        try:
            server = create_server(other, busy)
        except OSError:
            self.skipTest("die folgenden Ports sind auf diesem Rechner ebenfalls belegt")
        self.addCleanup(server.server_close)
        self.assertNotEqual(other.port, busy)
