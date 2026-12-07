"""Prüfungen für die Selbstprüfung (pyt/selfcheck.py), mit der das Bauskript die verpackte PYT.exe ausprobiert."""

from __future__ import annotations

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .helpers import ROOT

from pyt import app, selfcheck


class SelfCheckTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="pyt-test-"))
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def run_check(self, *arguments) -> tuple:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = selfcheck.run(*arguments)
        return code, output.getvalue()

    def test_report_names_every_check_and_goes_to_screen_and_file(self):
        target = self.folder / "bericht.txt"
        code, shown = self.run_check(str(target))
        report = target.read_text(encoding="utf-8")
        self.assertEqual(shown, report)
        self.assertTrue(report.startswith("PYT "))
        for name in ("Dateien der Weboberfläche", "Zeiterfassung (Probe in einem Wegwerf-Ordner)", "Zeichnen der Tasten"):
            self.assertIn(f"ok      {name}", report)
        # Das Programmfenster braucht einen Bildschirm; ohne ihn meldet die Prüfung genau das.
        window_ok = "ok      Programmfenster" in report
        self.assertEqual(code, 0 if window_ok else 1)
        self.assertIn("Ergebnis: alles in Ordnung" if window_ok else "Ergebnis: 1 Problem(e)", report)
        self.assertTrue(window_ok or "FEHLER  Programmfenster" in report)

    def test_missing_files_are_reported(self):
        with mock.patch.object(selfcheck, "WEB_DIR", self.folder):
            code, report = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("FEHLER  Dateien der Weboberfläche: FileNotFoundError: es fehlen: index.html", report)

    def test_every_needed_file_is_part_of_pyt(self):
        for name in selfcheck.NEEDED_FILES:
            self.assertTrue((ROOT / "web" / name).is_file(), name)

    def test_program_option_runs_the_check_without_touching_any_data(self):
        data = self.folder / "daten"
        target = self.folder / "bericht.txt"
        with contextlib.redirect_stdout(io.StringIO()):
            code = app.main(["--self-check", str(target), "--data", str(data)])
        self.assertIn(code, (0, 1))
        self.assertTrue(target.read_text(encoding="utf-8").startswith("PYT "))
        self.assertFalse(data.exists(), "die Selbstprüfung legt keinen Datenordner an")


if __name__ == "__main__":
    unittest.main()
