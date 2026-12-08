"""Prüfungen zu Urheber und Lizenz: Die Angaben stehen überall gleich."""

from __future__ import annotations

import re
import struct
import unittest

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

    def test_program_names_author_and_license(self):
        self.assertEqual(pyt.__author__, self.AUTHOR)
        self.assertEqual(pyt.__license__, "MIT")
        self.assertEqual(pyt.__copyright__, f"© 2026 {self.AUTHOR}")

    def test_page_and_guides_name_author_and_license(self):
        self.assertIn(f'<meta name="author" content="{self.AUTHOR}">', read("web", "index.html"))
        # Die Anleitung gibt es auf Englisch (README.md) und Deutsch (README.de.md); beide verweisen aufeinander.
        english, german = read("README.md"), read("README.de.md")
        self.assertIn(f"MIT license. © 2026 {self.AUTHOR}", english)
        self.assertIn(f"MIT-Lizenz. © 2026 {self.AUTHOR}", german)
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


if __name__ == "__main__":
    unittest.main()
