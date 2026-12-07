"""Prüfungen zum Ort des Datenordners."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .helpers import ROOT  # sorgt dafür, dass das Paket "pyt" gefunden wird

from pyt import paths

REAL_PROGRAM_DIR = paths.PROGRAM_DIR


class DataDirTests(unittest.TestCase):
    def setUp(self):
        # Ein leerer Programmordner: Ob neben dem echten PYT.pyw ein Ordner "data" liegt, darf den Test nicht beeinflussen.
        self.program_dir = Path(tempfile.mkdtemp(prefix="pyt-test-"))
        self.addCleanup(shutil.rmtree, self.program_dir, ignore_errors=True)
        patches = [
            mock.patch.object(paths, "PROGRAM_DIR", self.program_dir),
            mock.patch.dict(os.environ),
        ]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("PYT_DATA_DIR", None)

    def test_program_finds_its_own_files(self):
        self.assertEqual(REAL_PROGRAM_DIR, ROOT)
        self.assertTrue((REAL_PROGRAM_DIR / "PYT.pyw").is_file())
        self.assertTrue((paths.WEB_DIR / "index.html").is_file())

    def test_packaged_program_finds_its_files(self):
        # Als PYT.exe: Programmordner ist der Ordner der exe-Datei, die Weboberfläche liegt im Paket.
        exe_dir = self.program_dir / "Programs" / "PYT"
        bundle = exe_dir / "_internal"
        with mock.patch.object(paths.sys, "frozen", True, create=True), \
                mock.patch.object(paths.sys, "executable", str(exe_dir / "PYT.exe")), \
                mock.patch.object(paths.sys, "_MEIPASS", str(bundle), create=True):
            program, web = paths.locate()
        self.assertEqual(program, exe_dir.resolve())
        self.assertEqual(web, bundle / "web")

    def test_environment_variable_wins(self):
        (self.program_dir / "data").mkdir()
        wanted = self.program_dir / "woanders"
        os.environ["PYT_DATA_DIR"] = str(wanted)
        self.assertEqual(paths.default_data_dir(), wanted)

    def test_folder_next_to_the_program_is_used_when_it_exists(self):
        self.assertNotEqual(paths.default_data_dir(), self.program_dir / "data")
        (self.program_dir / "data").mkdir()
        self.assertEqual(paths.default_data_dir(), self.program_dir / "data")

    def test_windows_keeps_data_out_of_appdata_and_synced_folders(self):
        home = Path("C:/Users/anna")
        with mock.patch.object(paths.sys, "platform", "win32"), mock.patch.object(Path, "home", return_value=home):
            # Auch wenn Windows einen AppData-Ordner nennt, wird er nicht benutzt.
            os.environ["LOCALAPPDATA"] = str(home / "AppData" / "Local")
            found = paths.default_data_dir()
        # Direkt im Benutzerordner, also weder unter AppData noch unter Dokumente, Desktop oder OneDrive.
        self.assertEqual(found, home / "PYT-Daten")
        self.assertEqual(found.parent, home)
