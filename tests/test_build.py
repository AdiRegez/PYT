"""Tests für Teile des Windows-Bauskripts, die auf jedem System laufen."""

import importlib.util
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("pyt_build", ROOT / "packaging" / "windows" / "build.py")
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)


class WindowsNumberTests(unittest.TestCase):
    def test_beta_and_release_numbers(self):
        cases = {
            "1.0.0b1": "1.0.0", "1.0.0": "1.0.0", "1.2.3rc2": "1.2.3",
            "2.1": "2.1.0", "3": "3.0.0", "0.4.0": "0.4.0", "1.10.0a7": "1.10.0",
        }
        for given, expected in cases.items():
            self.assertEqual(build.windows_number(given), expected, given)

    def test_current_version_suits_windows(self):
        number = build.windows_number(build.version())
        self.assertRegex(number, r"^\d+\.\d+\.\d+$")
        self.assertTrue(all(0 <= int(part) <= 65535 for part in number.split(".")))

    def test_nonsense_is_refused(self):
        with self.assertRaises(SystemExit):
            build.windows_number("beta")

    def test_version_follows_python_rules(self):
        # Form nach PEP 440, damit Werkzeuge die Beta als Vorabversion erkennen.
        self.assertRegex(build.version(), r"^\d+\.\d+\.\d+((a|b|rc)\d+)?$")


class WorkflowTests(unittest.TestCase):
    """Der Bauauftrag für GitHub passt zum Bauskript."""

    def setUp(self):
        self.text = (ROOT / ".github" / "workflows" / "windows.yml").read_text(encoding="utf-8")

    def test_uses_strict_build_and_installer_test(self):
        self.assertIn("packaging/windows/build.py --skip-tests --strict", self.text)
        self.assertIn("packaging/windows/installer-test.ps1", self.text)
        self.assertTrue((ROOT / "packaging" / "windows" / "installer-test.ps1").is_file())

    def test_release_only_from_tag_or_explicit_request(self):
        self.assertIn("startsWith(github.ref, 'refs/tags/v') || (github.event_name == 'workflow_dispatch' && inputs.release)", self.text)
        self.assertIn("--verify-tag", self.text)
        self.assertIn("--target", self.text)
        # Ein im Browser angelegter Eintrag bekommt die Dateien angehängt statt einen Fehler.
        self.assertIn("gh release upload", self.text)

    def test_no_tabs(self):
        # YAML erlaubt keine Tabulatoren zum Einrücken.
        self.assertNotIn("\t", self.text)

    def test_line_endings_are_pinned(self):
        attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        for pattern in ("*.bat", "*.ps1"):
            self.assertRegex(attributes, re.escape(pattern) + r"\s+text eol=crlf")


if __name__ == "__main__":
    unittest.main()
