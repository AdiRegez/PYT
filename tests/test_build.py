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

    def test_portable_archive_has_the_same_name_everywhere(self):
        # «portable» versteht man auf Deutsch und auf Englisch. Bauskript und Bauauftrag müssen denselben Namen meinen.
        script = (ROOT / "packaging" / "windows" / "build.py").read_text(encoding="utf-8")
        self.assertIn('f"PYT-{number}-windows-portable.zip"', script)
        self.assertEqual(self.text.count("windows-portable.zip"), 2, "einmal für Artifacts, einmal für Releases")
        for path in (ROOT / ".github" / "workflows" / "windows.yml", ROOT / "Setup-bauen.bat",
                     ROOT / "packaging" / "windows" / "release-notes.md"):
            self.assertNotIn("tragbar.zip", path.read_text(encoding="utf-8"), path.name)

    def test_no_tabs(self):
        # YAML erlaubt keine Tabulatoren zum Einrücken.
        self.assertNotIn("\t", self.text)

    def test_line_endings_are_pinned(self):
        attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8")
        for pattern in ("*.bat", "*.ps1"):
            self.assertRegex(attributes, re.escape(pattern) + r"\s+text eol=crlf")


class InstallerLanguageTests(unittest.TestCase):
    """Der Installer spricht Deutsch und Englisch, und kein Text fehlt in einer der Sprachen."""

    def setUp(self):
        # Unter Windows legt Git die Datei mit Zeilenenden CR+LF ab (.gitattributes); hier zählt nur der Text.
        self.script = (ROOT / "packaging" / "windows" / "installer.nsi").read_bytes()[3:].decode("utf-8").replace("\r\n", "\n")
        # Fortsetzungszeilen (… \) zusammenziehen, dann steht jeder Text in einer Zeile.
        self.joined = re.sub(r"\\\n\s*", "", self.script)

    def texts(self) -> dict:
        found = {}
        for name, english, german in re.findall(r'^!insertmacro Text (TEXT_[A-Z_]+) "(.*?)" "(.*?)"$', self.joined, flags=re.M):
            self.assertNotIn(name, found, f"{name} ist doppelt")
            found[name] = (english, german)
        return found

    def test_english_comes_first_and_german_follows(self):
        languages = re.findall(r'^!insertmacro MUI_LANGUAGE "(\w+)"', self.script, flags=re.M)
        # Die erste Sprache gilt für alle, deren Windows keine der beiden spricht.
        self.assertEqual(languages, ["English", "German"])

    def test_every_text_exists_in_both_languages(self):
        texts = self.texts()
        self.assertGreater(len(texts), 20)
        for name, (english, german) in texts.items():
            self.assertTrue(english.strip() and german.strip(), name)
            self.assertNotEqual(english, german, name)
            self.assertNotRegex(english, "[äöüÄÖÜß«»]", f"{name}: der englische Text enthält deutsche Zeichen")
            self.assertNotIn("ß", german, name)
            # Gleich viele Absätze in beiden Sprachen.
            self.assertEqual(english.count("$\\r$\\n"), german.count("$\\r$\\n"), name)

    def test_pages_use_only_texts_that_exist_and_all_of_them(self):
        defined = set(self.texts())
        used = set(re.findall(r"\$\((TEXT_[A-Z_]+)\)", self.script))
        self.assertEqual(sorted(used - defined), [], "diese Texte fehlen")
        self.assertEqual(sorted(defined - used), [], "diese Texte benutzt keine Seite")

    def test_no_page_text_is_left_in_one_language_only(self):
        # Seitentexte und Namen der Bestandteile stehen als $(TEXT_…) da, nie fest in einer Sprache.
        for line in self.script.splitlines():
            if re.match(r"\s*!define MUI_[A-Z_]*(TEXT|TITLE)[A-Z_]* ", line):
                self.assertRegex(line, r'"\$\(TEXT_[A-Z_]+\)"$', line)
            if re.match(r"\s*Section (/o )?\"[^-]", line) and "Uninstall" not in line:
                self.assertRegex(line, r'Section (/o )?"\$\(TEXT_SECTION_[A-Z]+\)" Sec', line)

    def test_uninstall_page_uses_the_names_that_work(self):
        # MUI2 kennt für beide Seiten nur MUI_INSTFILESPAGE_…; mit «UN» davor erscheint stillschweigend der Standardtext.
        self.assertNotIn("MUI_UNINSTFILESPAGE_", self.script.replace("; Auch beim Entfernen", ""))
        self.assertEqual(self.script.count("!define MUI_INSTFILESPAGE_FINISHHEADER_TEXT"), 2)

    def test_confirm_text_fits_the_two_lines_the_page_shows(self):
        english, german = self.texts()["TEXT_REMOVE_TOP"]
        for text in (english, german):
            self.assertNotIn("$\\r$\\n", text)
            self.assertLessEqual(len(text), 150, text)

    def test_shortcuts_are_removed_even_if_briefly_held_open(self):
        # Ein Virenschutz hält eine frische Verknüpfung manchmal kurz offen; ein einfaches Delete scheitert dann still.
        # Gelöscht wird darum mit Wiederholung und Nachprüfung, der nicht mehr gewünschte Autostart gleich zu Beginn.
        self.assertIn("!macro DeleteSurely FILE", self.script)
        self.assertNotRegex(self.script, r'(?m)^\s*Delete "\$(SMSTARTUP|DESKTOP|SMPROGRAMS)\\PYT\.lnk"')
        for place in ("SMSTARTUP", "DESKTOP", "SMPROGRAMS"):
            self.assertIn(f'!insertmacro DeleteSurely "${place}\\PYT.lnk"', self.script)
        main = self.script[self.script.index('Section "$(TEXT_SECTION_MAIN)" SecMain'):]
        self.assertLess(main.index("Call AutostartAufraeumen"), main.index("File /r"))

    def test_website_comes_from_the_program_and_is_only_recorded(self):
        # Der Eintrag unter «Apps» nennt die Webseite. Die Adresse steht nur in pyt/links.py; das Bauskript reicht sie durch.
        from pyt.links import WEBSITE
        self.assertEqual(build.website(), WEBSITE + "/")
        self.assertIn('WriteRegStr HKCU "${UNINSTALL_KEY}" "URLInfoAbout" "${WEBSITE}"', self.script)
        self.assertIn('WriteRegStr HKCU "${UNINSTALL_KEY}" "HelpLink" "${WEBSITE}"', self.script)
        self.assertNotIn("http", self.script)  # das Skript selbst nennt keine Adresse und ruft nichts ab
        build_script = (ROOT / "packaging" / "windows" / "build.py").read_text(encoding="utf-8")
        self.assertIn('f"{define}WEBSITE={website()}"', build_script)

    def test_language_can_be_given_on_the_command_line(self):
        self.assertIn('${GetOptions} $R0 "/LANGUAGE=" $R1', self.script)
        self.assertIn("StrCpy $LANGUAGE ${LANG_GERMAN}", self.script)
        self.assertIn("StrCpy $LANGUAGE ${LANG_ENGLISH}", self.script)

    def test_third_party_notice_is_in_both_languages(self):
        self.assertIn("PYT enthält in dieser Windows-Fassung Software Dritter", build.THIRD_PARTY)
        self.assertIn("This Windows edition of PYT contains third-party software", build.THIRD_PARTY)
        # Beide Hälften nennen dieselben Lizenzdateien.
        german, english = build.THIRD_PARTY.split("English\n", 1)
        files = r"lizenzen\\[A-Za-z-]+\.(?:txt|terms)"
        self.assertEqual(sorted(set(re.findall(files, german))), sorted(set(re.findall(files, english))))


if __name__ == "__main__":
    unittest.main()
