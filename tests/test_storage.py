"""Tests für die Datenspeicherung und den CSV-Export."""

from __future__ import annotations

import json
import os
import sys
import unittest
import zipfile
from datetime import date, datetime

from .helpers import TrackerCase

from pyt.csvexport import build_csv, list_separator
from pyt.storage import DATA_VERSION, DEFAULT_CONFIG, StorageError, Store

LABELS = {
    "date": "Datum", "start": "Start", "end": "Ende", "duration": "Dauer",
    "minutes": "Minuten", "project": "Projekt", "comment": "Kommentar", "employer": "Arbeitgeber",
    "general": "Allgemein", "unknown_project": "Unbekanntes Projekt",
}


class StoreTests(TrackerCase):
    def test_files_are_readable_json_with_version(self):
        self.tracker.create_project({"name": "Schülergespräche"})
        with open(self.store.projects_path, encoding="utf-8") as handle:
            text = handle.read()
        data = json.loads(text)
        self.assertEqual(data["version"], DATA_VERSION)
        # Umlaute stehen lesbar in der Datei, nicht als ü.
        self.assertIn("Schülergespräche", text)
        self.assertTrue(text.endswith("\n"))

    def test_no_temp_files_remain(self):
        self.tracker.create_project({"name": "A"})
        self.tracker.start()
        self.clock.advance(minutes=5)
        self.tracker.stop()
        leftovers = [p for p in self.data_dir.rglob("*.tmp")]
        self.assertEqual(leftovers, [])

    def test_hand_edited_file_is_picked_up(self):
        self.tracker.create_project({"name": "Alt"})
        self.assertEqual(self.tracker.list_projects()[0]["name"], "Alt")
        with open(self.store.projects_path, encoding="utf-8") as handle:
            data = json.load(handle)
        data["projects"][0]["name"] = "Von Hand geändert"
        with open(self.store.projects_path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        # Sicherstellen, dass sich der Zeitstempel der Datei unterscheidet.
        stat = os.stat(self.store.projects_path)
        os.utime(self.store.projects_path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 2_000_000_000))
        self.assertEqual(self.tracker.list_projects()[0]["name"], "Von Hand geändert")

    def test_file_with_bom_is_accepted(self):
        with open(self.store.projects_path, "w", encoding="utf-8-sig") as handle:
            json.dump({"version": 1, "projects": [{"id": "p_1", "name": "Mit BOM"}]}, handle)
        self.assertEqual(self.store.load_projects()[0]["name"], "Mit BOM")

    def test_corrupt_entries_file_raises_and_is_not_overwritten(self):
        path = self.store.month_path("2026-11")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1, "entries": [ {"id": "e_1", ')
        with self.assertRaises(StorageError) as raised:
            self.tracker.list_entries(date(2026, 11, 27), date(2026, 11, 27))
        self.assertEqual(raised.exception.code, "corrupt")
        self.assertIn("Zeile", raised.exception.detail)
        with open(path, encoding="utf-8") as handle:
            self.assertTrue(handle.read().startswith('{"version": 1, "entries": ['))

    def test_corrupt_state_file_is_set_aside(self):
        with open(self.store.state_path, "w", encoding="utf-8") as handle:
            handle.write("das ist kein JSON")
        with self.assertLogs("pyt.storage", level="ERROR"):
            state = self.store.load_state()
        self.assertIsNone(state["running"])
        moved = [p.name for p in self.data_dir.iterdir() if ".defekt-" in p.name]
        self.assertEqual(len(moved), 1)

    def test_newer_data_version_is_refused(self):
        with open(self.store.projects_path, "w", encoding="utf-8") as handle:
            json.dump({"version": DATA_VERSION + 1, "projects": []}, handle)
        with self.assertRaises(StorageError) as raised:
            self.store.load_projects()
        self.assertEqual(raised.exception.code, "newer_version")

    def test_config_gets_defaults_and_repairs_bad_values(self):
        with open(self.store.config_path, "w", encoding="utf-8") as handle:
            json.dump({"version": 1, "port": "achtzig", "sound": "ja", "min_entry_seconds": -5, "eigenes": 1}, handle)
        config = self.store.load_config()
        self.assertEqual(config["port"], DEFAULT_CONFIG["port"])
        self.assertIs(config["sound"], True)
        self.assertEqual(config["min_entry_seconds"], 0)  # auf den erlaubten Bereich begrenzt
        self.assertEqual(config["hotkey_primary"], "F13")
        self.assertEqual(config["eigenes"], 1)  # Unbekanntes bleibt erhalten.

    def test_empty_month_file_is_removed(self):
        self.clock.set("2026-11-27T12:00:00")
        entry = self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        self.assertTrue(self.store.month_path("2026-11").exists())
        self.tracker.delete_entry(entry["id"])
        self.assertFalse(self.store.month_path("2026-11").exists())
        self.assertEqual(self.store.month_keys(), [])

    def test_month_keys_ignore_foreign_files(self):
        (self.store.entries_dir / "notizen.txt").write_text("x", encoding="utf-8")
        (self.store.entries_dir / "2026-11.json.tmp").write_text("x", encoding="utf-8")
        self.assertEqual(self.store.month_keys(), [])

    def test_backup_contains_all_data_files(self):
        self.clock.set("2026-11-27T12:00:00")
        self.tracker.create_project({"name": "P"})
        self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        target = self.store.backup(self.clock.now(), manual=True)
        self.assertEqual(target.name, "pyt-sicherung-2026-11-27_120000.zip")
        with zipfile.ZipFile(target) as archive:
            names = sorted(archive.namelist())
        self.assertEqual(names, ["entries/2026-11.json", "projects.json"])

    def test_old_backups_are_pruned(self):
        self.tracker.create_project({"name": "P"})
        for day in range(1, 36):
            self.store.backup(datetime(2026, 1, 1).astimezone().replace(day=min(day, 28), hour=day % 24, minute=day),
                              manual=True)
        self.assertLessEqual(len(list(self.store.backup_dir.glob("*.zip"))), 30)

    def test_second_store_on_same_folder_sees_data(self):
        self.tracker.create_project({"name": "Geteilt"})
        other = Store(self.data_dir)
        self.assertEqual(other.load_projects()[0]["name"], "Geteilt")


class CsvTests(TrackerCase):
    START = "2026-11-27T17:00:00"

    def _csv_lines(self, first, last):
        data = build_csv(self.tracker.export_rows(first, last), LABELS)
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"))  # Kennung, an der Excel UTF-8 erkennt
        return data.decode("utf-8-sig").split("\r\n")

    def test_rows_and_format(self):
        employer = self.tracker.create_employer({"name": "Schule Muster"})
        project = self.tracker.create_project({"name": "Mathe 3b", "employer": employer["id"]})
        self.tracker.create_entry({
            "start": "2026-11-27T08:00", "end": "2026-11-27T09:30",
            "project": project["id"], "comment": "Prüfung; korrigiert",
        })
        self.tracker.create_entry({"start": "2026-11-27T10:00:00", "end": "2026-11-27T10:00:40"})
        lines = self._csv_lines(date(2026, 11, 27), date(2026, 11, 27))
        self.assertEqual(lines[0], "Datum;Start;Ende;Dauer;Minuten;Projekt;Kommentar;Arbeitgeber")
        self.assertEqual(lines[1], '2026-11-27;08:00:00;09:30:00;1:30:00;90;Mathe 3b;"Prüfung; korrigiert";Schule Muster')
        self.assertEqual(lines[2], "2026-11-27;10:00:00;10:00:40;0:00:40;1;Allgemein;;")
        self.assertEqual(lines[3], "")

    def test_running_entry_is_not_exported(self):
        self.tracker.start()
        self.clock.advance(minutes=10)
        lines = self._csv_lines(date(2026, 11, 27), date(2026, 11, 27))
        self.assertEqual(len([line for line in lines if line]), 1)

    def test_another_separator_quotes_what_contains_it(self):
        self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:30", "comment": "Lesen, rechnen; turnen"})
        data = build_csv(self.tracker.export_rows(date(2026, 11, 27), date(2026, 11, 27)), LABELS, ",")
        lines = data.decode("utf-8-sig").split("\r\n")
        self.assertEqual(lines[0], "Datum,Start,Ende,Dauer,Minuten,Projekt,Kommentar,Arbeitgeber")
        self.assertEqual(lines[1], '2026-11-27,08:00:00,09:30:00,1:30:00,90,Allgemein,"Lesen, rechnen; turnen",')

    def test_formula_like_text_is_defused(self):
        self.tracker.create_entry({
            "start": "2026-11-27T08:00", "end": "2026-11-27T09:00",
            "comment": "=SUMME(A1:A9)",
        })
        lines = self._csv_lines(date(2026, 11, 27), date(2026, 11, 27))
        self.assertTrue(lines[1].endswith(";'=SUMME(A1:A9);"))

    def test_line_breaks_in_comment_become_spaces(self):
        self.tracker.create_entry({
            "start": "2026-11-27T08:00", "end": "2026-11-27T09:00",
            "comment": "Zeile eins\nZeile zwei",
        })
        lines = self._csv_lines(date(2026, 11, 27), date(2026, 11, 27))
        self.assertTrue(lines[1].endswith(";Zeile eins Zeile zwei;"))


class ListSeparatorTests(unittest.TestCase):
    """Excel liest CSV-Dateien mit dem «Listentrennzeichen» aus den Regionseinstellungen von Windows."""

    def test_windows_decides(self):
        self.assertEqual(list_separator("en", "win32", lambda: ";"), ";")  # englisches PYT auf Schweizer Windows
        self.assertEqual(list_separator("de", "win32", lambda: ","), ",")  # deutsches PYT auf amerikanischem Windows
        self.assertEqual(list_separator("de", "win32", lambda: "\t"), "\t")

    def test_without_windows_the_language_decides(self):
        for platform in ("linux", "darwin"):
            self.assertEqual(list_separator("de", platform), ";")
            self.assertEqual(list_separator("en", platform), ",")

    def test_odd_answers_fall_back_to_the_language(self):
        for answer in ("", "ab", " ", '"', "x", None, 7):
            self.assertEqual(list_separator("de", "win32", lambda: answer), ";", repr(answer))
            self.assertEqual(list_separator("en", "win32", lambda: answer), ",", repr(answer))

    def test_a_failing_windows_call_does_not_break_the_export(self):
        def broken():
            raise OSError("kein Windows")

        with self.assertLogs("pyt.csvexport", level="ERROR"):
            self.assertEqual(list_separator("en", "win32", broken), ",")

    @unittest.skipUnless(sys.platform == "win32", "nur unter Windows")
    def test_real_windows_answers_with_one_usable_character(self):
        self.assertIn(list_separator("de"), ";,\t|:")
