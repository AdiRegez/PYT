"""Prüfungen zu Urheber und Lizenz: Die Angaben stehen überall gleich."""

from __future__ import annotations

import json
import re
import struct
import unittest
from pathlib import PurePosixPath

from .helpers import ROOT

import pyt


def read(*parts) -> str:
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


def font_names(path) -> dict:
    """Die Windows-Einträge der Namenstabelle einer Schrift: {Feldnummer: Text}.

    TrueType liest die Standardbibliothek selbst; WOFF2 ist mit Brotli gepackt und braucht fontTools.
    """
    if path.suffix == ".woff2":
        try:
            from fontTools.ttLib import TTFont
        except ImportError:
            raise unittest.SkipTest("fontTools fehlt; WOFF2 lässt sich ohne nicht lesen")
        table = TTFont(path)["name"]
        return {record.nameID: record.toUnicode() for record in table.names if record.platformID == 3}
    data = path.read_bytes()
    names = {}
    for index in range(struct.unpack(">H", data[4:6])[0]):
        tag, _checksum, offset, _length = struct.unpack(">4sIII", data[12 + index * 16:28 + index * 16])
        if tag != b"name":
            continue
        count, strings = struct.unpack(">HH", data[offset + 2:offset + 6])
        for record in range(count):
            platform, _encoding, _language, name_id, length, start = struct.unpack(
                ">HHHHHH", data[offset + 6 + record * 12:offset + 18 + record * 12])
            if platform == 3:
                names[name_id] = data[offset + strings + start:offset + strings + start + length].decode("utf-16-be")
    return names


class LicenseTests(unittest.TestCase):
    AUTHOR = "Adrian Regez"

    def test_license_file_is_mit_and_names_the_author(self):
        text = read("LICENSE")
        self.assertTrue(text.startswith("MIT License"))
        self.assertIn(f"Copyright (c) 2026 {self.AUTHOR}", text)
        self.assertIn("Permission is hereby granted, free of charge", text)
        self.assertIn('THE SOFTWARE IS PROVIDED "AS IS"', text)
        # GitHub erkennt die Lizenz nur am unveränderten Wortlaut; die Ausnahmen stehen in NOTICE.md.
        self.assertTrue(text.rstrip().endswith("OTHER DEALINGS IN THE\nSOFTWARE."))
        self.assertNotIn("NOTICE", text)

    def test_program_names_author_and_license(self):
        self.assertEqual(pyt.__author__, self.AUTHOR)
        self.assertEqual(pyt.__license__, "MIT")
        self.assertEqual(pyt.__copyright__, f"© 2026 {self.AUTHOR}")

    def test_page_and_guides_name_author_and_license(self):
        self.assertIn(f'<meta name="author" content="{self.AUTHOR}">', read("web", "index.html"))
        # Die Anleitung gibt es auf Englisch (README.md) und Deutsch (README.de.md); beide verweisen aufeinander.
        english, german = read("README.md"), read("README.de.md")
        self.assertIn(f"© 2026 {self.AUTHOR}. PYT is free software", english)
        self.assertIn(f"© 2026 {self.AUTHOR}. PYT ist freie Software", german)
        self.assertIn("**Program code:** MIT license", english)
        self.assertIn("**Programmcode:** MIT-Lizenz", german)
        self.assertIn("[Deutsch](README.de.md)", english)
        self.assertIn("[English](README.md)", german)
        for code in ("de", "en"):
            self.assertIn("{copyright}", read("web", "lang", f"{code}.json"))

    def test_guides_name_the_current_version_and_only_existing_pictures(self):
        for name in ("README.md", "README.de.md"):
            text = read(name)
            self.assertIn(f"`{pyt.__version__}`", text, name)
            self.assertIn(f"PYT-Setup-{pyt.__version__}.exe", text, name)
            self.assertIn(f"PYT-{pyt.__version__}-windows-portable.zip", text, name)
            pictures = re.findall(r"\]\((docs/[^)]+)\)", text) + re.findall(r'src="(docs/[^"]+)"', text)
            self.assertGreater(len(pictures), 8, name)
            for picture in pictures:
                self.assertTrue((ROOT / picture).is_file(), f"{name}: {picture}")
            for linked in re.findall(r"\]\(([A-Z]+(?:\.de)?\.md)\)", text):
                self.assertTrue((ROOT / linked).is_file(), f"{name}: {linked}")

    def test_windows_installer_names_the_same_author_and_version_source(self):
        installer = read("packaging", "windows", "installer.nsi")
        self.assertIn(f'!define PUBLISHER "{self.AUTHOR}"', installer)
        self.assertIn("MIT-Lizenz", installer)
        build = read("packaging", "windows", "build.py")
        self.assertIn(f'AUTHOR = "{self.AUTHOR}"', build)
        # Die Versionsnummer steht nur an einer Stelle; das Bauskript liest sie von dort.
        self.assertEqual(re.findall(r'__version__ = "([^"]+)"', read("pyt", "__init__.py")), [pyt.__version__])
        self.assertNotIn(pyt.__version__, installer)
        self.assertNotIn(pyt.__version__, build)

    def test_window_fonts_keep_their_own_license(self):
        self.assertIn("Lilita One", read("web", "fonts", "Lilita-OFL.txt"))
        self.assertIn("SIL OPEN FONT LICENSE", read("web", "fonts", "Figtree-OFL.txt"))

    def test_modified_fonts_do_not_carry_the_reserved_name(self):
        # Gekürzte und umgewandelte Schriften sind nach der Open Font License «Modified Versions».
        # Der geschützte Name «Lilita One» darf dann nicht ihr Name sein; Urheber und Lizenz bleiben drin.
        fonts = ROOT / "web" / "fonts"
        self.assertEqual([p.name for p in fonts.iterdir() if "lilita" in p.name.lower() and p.suffix != ".txt"], [])
        for name in ("pyt-display.ttf", "pyt-counter.ttf"):
            table = font_names(fonts / name)
            self.assertTrue(table[1].startswith("PYT "), name)
            for name_id in (1, 3, 4, 6, 16, 17):
                self.assertNotIn("Lilita", table.get(name_id, ""), f"{name}: Feld {name_id}")
            self.assertIn("Juan Montoreano", table[0], name)
            self.assertIn("Open Font License", table[13], name)
        self.assertNotIn("Lilita One", read("web", "css", "pyt.css").split("--font-display")[1].split(";")[0])

    def test_web_font_does_not_carry_the_reserved_name(self):
        table = font_names(ROOT / "web" / "fonts" / "pyt-display.woff2")
        self.assertEqual(table[1], "PYT Display")
        for name_id in (1, 3, 4, 6, 16, 17):
            self.assertNotIn("Lilita", table.get(name_id, ""), f"Feld {name_id}")
        self.assertIn("Juan Montoreano", table[0])
        self.assertIn("Open Font License", table[13])


class NoticeTests(unittest.TestCase):
    """NOTICE.md sagt, welche Lizenz für welchen Teil gilt: Code MIT, Dokumentation und Bilder CC BY 4.0,
    Name und Logo keine. Die Liste der Dateien muss zum Projekt passen."""

    def setUp(self):
        self.notice = read("NOTICE.md")
        english, german = self.notice.split("\n## Deutsch\n")
        self.sections = {"en": english.split("\n## English\n")[1], "de": german}

    @staticmethod
    def paths(text):
        return {item for item in re.findall(r"`([^`\s]+)`", text) if item.startswith(("web/", "docs/"))}

    def test_both_languages_name_the_same_files(self):
        self.assertEqual(self.paths(self.sections["en"]), self.paths(self.sections["de"]))
        for section in self.sections.values():
            self.assertIn("https://creativecommons.org/licenses/by/4.0/", section)
            self.assertIn("CC BY 4.0", section)

    def test_every_named_file_exists(self):
        for pattern in self.paths(self.notice):
            with self.subTest(pattern=pattern):
                self.assertTrue(list(ROOT.glob(pattern)), f"{pattern} passt auf keine Datei")

    def test_every_image_of_the_interface_is_assigned(self):
        # Kommt ein Bild dazu, muss NOTICE.md sagen, ob es zum Logo gehört oder unter CC BY 4.0 steht.
        patterns = self.paths(self.notice)
        for path in sorted((ROOT / "web" / "img").iterdir()):
            relative = PurePosixPath(path.relative_to(ROOT).as_posix())
            with self.subTest(file=str(relative)):
                self.assertTrue(any(relative.match(pattern) for pattern in patterns), f"{relative} fehlt in NOTICE.md")

    def test_guides_and_about_section_say_the_same(self):
        for name in ("README.md", "README.de.md", "CONTRIBUTING.md"):
            with self.subTest(file=name):
                text = read(name)
                self.assertIn("NOTICE.md", text)
                self.assertIn("CC BY 4.0", text)
        for code in ("de", "en"):
            with self.subTest(lang=code):
                texts = json.loads(read("web", "lang", f"{code}.json"))
                self.assertIn("{license}", texts["settings.license"])
                self.assertIn("CC BY 4.0", texts["settings.license"])
                self.assertIn("PYT", texts["settings.brand"])
        self.assertIn("t('settings.brand')", read("web", "js", "views", "settings.js"))


if __name__ == "__main__":
    unittest.main()
