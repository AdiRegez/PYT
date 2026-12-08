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


class LicenseCopyTests(unittest.TestCase):
    """Der Bau findet die Lizenz von Tcl auch dann, wenn Python sie nicht mitbringt."""

    def setUp(self):
        import tempfile
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.folder, True)
        self.payload = self.folder / "payload"
        self.payload.mkdir()
        self.originals = (build.python_license, build.tcl_tk_licenses, build.say)
        self.addCleanup(self._restore)
        build.say = lambda *args, **kwargs: None

    def _restore(self):
        build.python_license, build.tcl_tk_licenses, build.say = self.originals

    def _python_license(self, text):
        path = self.folder / "LICENSE.txt"
        path.write_text(text, encoding="utf-8")
        build.python_license = lambda: path

    def test_shipped_copy_is_the_official_tcl_text(self):
        text = build.TCL_LICENSE_COPY.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("This software is copyrighted by the Regents of the University of"))
        self.assertIn("ActiveState", text)
        self.assertNotIn("Tk", text.split())

    def test_tcl_copy_is_used_when_python_has_only_tk(self):
        self._python_license("PSF LICENSE AGREEMENT")
        tk = self.folder / "tk-license.terms"
        tk.write_text("Tk", encoding="utf-8")
        build.tcl_tk_licenses = lambda: {"tk": tk}
        self.assertEqual(build.add_licenses(self.payload), [])
        copied = (self.payload / "lizenzen" / "tcl-license.terms").read_text(encoding="utf-8")
        self.assertEqual(copied, build.TCL_LICENSE_COPY.read_text(encoding="utf-8"))

    def test_wrapped_sentence_in_python_license_counts(self):
        self._python_license("This copy of Python includes tcl: copyrighted by the Regents of the University of\n"
                             "California, Sun Microsystems ...")
        build.tcl_tk_licenses = lambda: {}
        self.assertEqual(build.add_licenses(self.payload), [])

    def test_missing_python_license_is_reported(self):
        build.python_license = lambda: None
        build.tcl_tk_licenses = lambda: {}
        missing = build.add_licenses(self.payload)
        self.assertEqual(len(missing), 2, missing)   # Python und Tk; Tcl kommt aus der Abschrift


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

    def test_installer_script_is_marked_as_utf8(self):
        # Ohne BOM liest makensis unter Windows das Skript als ANSI: «für» erscheint als «fÃ¼r».
        data = (ROOT / "packaging" / "windows" / "installer.nsi").read_bytes()
        self.assertTrue(data.startswith(b"\xef\xbb\xbf"), "installer.nsi braucht eine UTF-8-BOM")
        text = data[3:].decode("utf-8")
        self.assertIn("PYT – Punch Your Time", text)
        self.assertNotIn("\ufeff", text, "nur eine BOM ganz am Anfang")

    def test_makensis_is_told_the_input_is_utf8(self):
        calls = []
        originals = (build.find_makensis, build.run, build.say)
        self.addCleanup(lambda: (setattr(build, "find_makensis", originals[0]), setattr(build, "run", originals[1]),
                                 setattr(build, "say", originals[2])))
        build.find_makensis = lambda: "makensis"
        build.run = lambda command, **kwargs: calls.append(command)
        build.say = lambda *args, **kwargs: None
        build.build_installer(Path("payload"), "1.0.0b1")
        command = calls[0]
        position = [part.lstrip("/-") for part in command].index("INPUTCHARSET")
        self.assertEqual(command[position + 1], "UTF8")
        self.assertLess(position, len(command) - 1 - 1, "vor dem Skript")

    def test_installer_test_checks_the_shown_name(self):
        script = (ROOT / "packaging" / "windows" / "installer-test.ps1").read_bytes()
        self.assertTrue(script.startswith(b"\xef\xbb\xbf"), "PowerShell 5.1 braucht die BOM für Umlaute")
        self.assertIn("[char]0x2013", script.decode("utf-8"))

    def test_installer_paths_use_backslashes(self):
        # makensis unter Windows findet bei «${PAYLOAD}/*.*» keine Dateien; «\\» geht auf beiden Systemen.
        installer = (ROOT / "packaging" / "windows" / "installer.nsi").read_text(encoding="utf-8")
        self.assertNotRegex(installer, r"\$\{[A-Z_]+\}/")
        self.assertIn('File /r "${PAYLOAD}\\*.*"', installer)

    def test_no_tabs(self):
        # YAML erlaubt keine Tabulatoren zum Einrücken.
        self.assertNotIn("\t", self.text)

    def test_line_endings_are_pinned(self):
        attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        for pattern in ("*.bat", "*.ps1"):
            self.assertRegex(attributes, re.escape(pattern) + r"\s+text eol=crlf")


if __name__ == "__main__":
    unittest.main()
