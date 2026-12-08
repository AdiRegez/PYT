"""Tests für die Sprachwahl: Sprache des Computers, Einstellung, Wechsel im Betrieb."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .helpers import ROOT

from pyt import i18n
from pyt.i18n import I18n, resolve_language, system_language

LANG_DIR = ROOT / "web" / "lang"


class SystemLanguageTests(unittest.TestCase):
    def test_windows_display_language_decides(self):
        # Deutsch in allen Ländern (Deutschland 0x0407, Schweiz 0x0807, Österreich 0x0C07) → Deutsch.
        for number in (0x0407, 0x0807, 0x0C07, 0x1407):
            self.assertEqual(system_language("win32", windows_language=number), "de", hex(number))
        # Englisch und alles, was PYT nicht spricht (Französisch, Italienisch, Japanisch) → Englisch.
        for number in (0x0409, 0x0809, 0x100C, 0x0810, 0x0411):
            self.assertEqual(system_language("win32", windows_language=number), "en", hex(number))

    def test_a_failing_windows_call_never_stops_the_start(self):
        with self.assertLogs("pyt.i18n", level="ERROR"):
            self.assertEqual(system_language("win32", windows_language="kaputt"), "en")

    def test_elsewhere_the_usual_environment_variables_decide(self):
        self.assertEqual(system_language("linux", {"LANG": "de_CH.UTF-8"}), "de")
        self.assertEqual(system_language("darwin", {"LANG": "en_US.UTF-8"}), "en")
        self.assertEqual(system_language("linux", {"LANG": "fr_CH.UTF-8"}), "en")
        # LC_ALL geht vor LANG; leere Werte zählen nicht.
        self.assertEqual(system_language("linux", {"LC_ALL": "de_DE", "LANG": "en_US"}), "de")
        self.assertEqual(system_language("linux", {"LC_ALL": "", "LC_MESSAGES": "de_AT", "LANG": "en_US"}), "de")
        self.assertEqual(system_language("linux", {}), "en")
        self.assertEqual(system_language("linux", {"LANG": "C"}), "en")

    def test_setting_wins_over_the_computer(self):
        with mock.patch.object(i18n, "system_language", return_value="en"):
            self.assertEqual(resolve_language("de"), "de")
            self.assertEqual(resolve_language("en"), "en")
            self.assertEqual(resolve_language("auto"), "en")
            # Von Hand in config.json eingetragener Unsinn wirkt wie «auto».
            self.assertEqual(resolve_language("klingonisch"), "en")
            self.assertEqual(resolve_language(None), "en")
        with mock.patch.object(i18n, "system_language", return_value="de"):
            self.assertEqual(resolve_language("auto"), "de")


class SwitchTests(unittest.TestCase):
    def test_default_is_german_and_english_can_be_chosen(self):
        self.assertEqual(I18n(LANG_DIR).t("punch.in"), "Einstempeln")
        english = I18n(LANG_DIR, "en")
        self.assertEqual(english.language, "en")
        self.assertEqual(english.t("punch.in"), "Punch in")
        self.assertEqual(english.t("toast.in_detail", project="Mathe", time="08:02"), "“Mathe” since 08:02")

    def test_language_changes_while_running(self):
        texts = I18n(LANG_DIR)
        translate = texts.t  # so halten Fenster und Server die Texte fest
        self.assertEqual(translate("window.quit"), "Beenden")
        texts.set_language("en")
        self.assertEqual((texts.language, translate("window.quit")), ("en", "Quit"))
        texts.set_language("de")
        self.assertEqual((texts.language, translate("window.quit")), ("de", "Beenden"))

    def test_unknown_language_becomes_german(self):
        texts = I18n(LANG_DIR, "xx")
        self.assertEqual((texts.language, texts.t("punch.out")), ("de", "Ausstempeln"))

    def test_missing_translation_falls_back_to_the_german_text(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "de.json").write_text(json.dumps({"a": "eins", "b": "zwei"}), encoding="utf-8")
            Path(folder, "en.json").write_text(json.dumps({"a": "one"}), encoding="utf-8")
            texts = I18n(folder, "en")
            self.assertEqual((texts.t("a"), texts.t("b"), texts.t("c")), ("one", "zwei", "c"))

    def test_missing_language_file_leaves_german(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "de.json").write_text(json.dumps({"a": "eins"}), encoding="utf-8")
            with self.assertLogs("pyt.i18n", level="ERROR"):
                texts = I18n(folder, "en")
            self.assertEqual(texts.t("a"), "eins")


if __name__ == "__main__":
    unittest.main()
