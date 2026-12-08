"""Prüfungen über die Dateien der Weboberfläche und über die Zusagen von PYT.

- Jeder Text, den das Programm benutzt, steht in der Sprachdatei.
- Die Weboberfläche verweist nur auf Dateien, die es gibt, und auf keine Adresse im Internet.
- Das Programm selbst enthält keinen Code, der ins Internet greift.
"""

from __future__ import annotations

import json
import re
import unittest

from .helpers import ROOT

from pyt.core import PALETTE

WEB = ROOT / "web"
PACKAGE = ROOT / "pyt"

GROUPS = (
    "a11y|action|breaks|card|color|csv|duration|entries|entry|error|header|list|nav|notice|offline|"
    "employer|pause|project|projects|punch|report|search|settings|startup|target|toast|window"
)
KEY_LITERAL = re.compile(r"""['"`]((?:%s)\.[a-z0-9_]+)['"`]""" % GROUPS)

# Schlüssel, die zur Laufzeit zusammengesetzt werden.
DYNAMIC_KEYS = (
    ["report.preset_" + name for name in ("week", "last_week", "month", "last_month", "custom")]
    + ["color.%d" % number for number in range(1, 9)]
    + ["pause.kind_" + name for name in ("coffee", "meal", "smoke", "toilet", "phone", "other")]
    + ["report.show_" + name for name in ("projects", "employers", "days", "pauses", "moves")]
    + ["settings.hotkey_" + name for name in ("in_use", "failed", "unsupported", "duplicate", "invalid", "needs_modifier")]
)


def read(path) -> str:
    return path.read_text(encoding="utf-8")


def source_files():
    yield WEB / "index.html"
    yield from sorted(WEB.glob("js/**/*.js"))
    yield from sorted(PACKAGE.glob("*.py"))


class LanguageFileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strings = json.loads(read(WEB / "lang" / "de.json"))

    def used_keys(self) -> set:
        keys = set(DYNAMIC_KEYS)
        for path in source_files():
            # Dateinamen wie "projects.json" sehen aus wie Schlüssel, sind aber keine.
            keys.update(key for key in KEY_LITERAL.findall(read(path)) if not key.endswith(".json"))
        html = read(WEB / "index.html")
        keys.update(re.findall(r'data-i18n="([^"]+)"', html))
        for pairs in re.findall(r'data-i18n-attr="([^"]+)"', html):
            keys.update(pair.split(":")[1].strip() for pair in pairs.split(","))
        # Fehlerkennungen aus dem Python-Code: Die Meldung dazu heisst "error.<Kennung>".
        for path in sorted(PACKAGE.glob("*.py")):
            text = read(path)
            for code in re.findall(r'TrackerError\(\s*"([a-z_]+)"', text):
                keys.add("error." + code)
            for code in re.findall(r'ApiError\(\s*\d+,\s*"([a-z_]+)"', text):
                keys.add("error." + code)
            for code in re.findall(r'HotkeyError\(\s*"([a-z_]+)"', text):
                keys.add("error." + code)
            for code in re.findall(r'StorageError\(\s*"([a-z_]+)"', text):
                keys.add("error.storage_" + code)
        keys.update(["error.internal", "error.unknown", "error.method_not_allowed", "error.not_found"])
        return keys

    def test_every_used_text_exists(self):
        missing = sorted(self.used_keys() - set(self.strings))
        self.assertEqual(missing, [], "Diese Texte fehlen in web/lang/de.json")

    def test_no_text_is_left_over(self):
        unused = sorted(set(self.strings) - self.used_keys())
        self.assertEqual(unused, [], "Diese Texte in web/lang/de.json benutzt niemand mehr")

    def test_texts_are_not_empty_and_use_swiss_spelling(self):
        for key, text in self.strings.items():
            self.assertIsInstance(text, str, key)
            self.assertTrue(text.strip() or key == "list.or", key)
            self.assertNotIn("ß", text, key)

    def test_placeholders_are_well_formed(self):
        for key, text in self.strings.items():
            self.assertEqual(text.count("{"), text.count("}"), key)
            for name in re.findall(r"\{([^}]*)\}", text):
                self.assertRegex(name, r"^[a-z_]+$", key)


class WebFileTests(unittest.TestCase):
    def test_palette_is_the_same_in_program_and_interface(self):
        lights = re.findall(r"\{ light: '(#[0-9a-f]{6})', dark: '#[0-9a-f]{6}' \}", read(WEB / "js" / "store.js"))
        self.assertEqual(lights[:len(PALETTE)], PALETTE)

    def test_page_refers_only_to_existing_files(self):
        html = read(WEB / "index.html")
        for reference in re.findall(r'(?:href|src)="([^"#][^"]*)"', html):
            self.assertTrue((WEB / reference).is_file(), reference)
        css = read(WEB / "css" / "pyt.css")
        for reference in re.findall(r'url\("([^"]+)"\)', css):
            self.assertTrue((WEB / "css" / reference).resolve().is_file(), reference)

    def test_there_is_exactly_one_logo(self):
        # Ein Logo für alles: die Uhrfigur, die ein Boxhandschuh trifft. Das Favicon ist dieselbe Idee,
        # vereinfacht, damit sie im Browser-Tab erkennbar bleibt; läuft die Zeit, ist der Handschuh grün statt rot.
        mark = read(WEB / "img" / "logo-mark.svg")
        drawing = re.search(r"<svg[^>]*>(?:<title>[^<]*</title>)?(.*)</svg>", mark, flags=re.DOTALL).group(1)
        self.assertIn(drawing, read(ROOT / "docs" / "logo.svg"), "das Logo der Anleitung enthält dasselbe Zeichen")
        plain = read(WEB / "img" / "favicon.svg")
        self.assertEqual(plain.count('fill="#d8402a"'), 2, "der Handschuh besteht aus zwei roten Flächen")
        self.assertEqual(plain.replace('fill="#d8402a"', 'fill="#1e9e62"'), read(WEB / "img" / "favicon-running.svg"),
                         "Favicon «läuft» = dasselbe Favicon mit grünem Handschuh")
        files = sorted(path.name for path in (WEB / "img").iterdir())
        allowed = re.compile(
            r"^(logo-mark\.svg|favicon(-running)?\.svg|icon-\d+\.png|pyt\.ico"
            r"|pyt-running\.ico|icon-running-64\.png|taskbar-running\.ico"
            r"|mascot-(dance|point)(-\d+)?\.(svg|png)|pause-(coffee|meal|smoke|toilet|phone|other)\.svg)$")
        self.assertEqual([name for name in files if not allowed.match(name)], [])
        used = set()
        for path in source_files():
            used.update(re.findall(r"img/([a-z0-9-]+\.svg)", read(path)))
        self.assertEqual(used, {"logo-mark.svg", "favicon.svg", "favicon-running.svg", "mascot-dance.svg", "mascot-point.svg"})
        for kind in ("coffee", "meal", "smoke", "toilet", "phone", "other"):
            self.assertTrue((WEB / "img" / f"pause-{kind}.svg").is_file(), kind)
        self.assertEqual(sorted(path.name for path in (ROOT / "docs").glob("logo*")), ["logo.png", "logo.svg"])

    def test_scripts_refer_only_to_existing_images_and_fonts(self):
        for path in sorted(WEB.glob("js/**/*.js")):
            for reference in re.findall(r"""['"](img/[A-Za-z0-9_./-]+)['"]""", read(path)):
                self.assertTrue((WEB / reference).is_file(), f"{path.name}: {reference}")
        css = read(WEB / "css" / "pyt.css")
        fonts = re.findall(r'url\("\.\./fonts/([^"]+)"\)', css)
        self.assertEqual(sorted(fonts), sorted(p.name for p in (WEB / "fonts").glob("*.woff2")))
        # Zu jeder mitgelieferten Schrift liegt der Lizenztext bei.
        licenses = {"figtree": "Figtree-OFL.txt", "pyt": "Lilita-OFL.txt"}
        for font in fonts:
            self.assertTrue((WEB / "fonts" / licenses[font.split("-")[0]]).is_file(), font)

    def test_script_imports_resolve(self):
        for path in sorted(WEB.glob("js/**/*.js")):
            for reference in re.findall(r"""from\s+'([^']+)'""", read(path)):
                self.assertTrue(reference.startswith("."), f"{path.name}: {reference}")
                self.assertTrue((path.parent / reference).resolve().is_file(), f"{path.name}: {reference}")

    def test_interface_contains_no_internet_address(self):
        # Die einzige erlaubte Zeichenfolge mit "http" ist der Name des SVG-Formats; er wird nie abgerufen.
        allowed = "http://www.w3.org/2000/svg"
        for path in sorted(WEB.rglob("*")):
            if path.suffix not in (".html", ".css", ".js", ".svg", ".json"):
                continue
            text = read(path).replace(allowed, "")
            self.assertIsNone(re.search(r"https?://|//[a-z0-9.-]+\.[a-z]{2,}/", text), path.name)

    def test_page_has_no_inline_script_or_style(self):
        html = read(WEB / "index.html")
        self.assertIsNone(re.search(r"<script(?![^>]*\bsrc=)", html))
        self.assertNotIn("<style", html)
        self.assertIsNone(re.search(r"\sstyle=", html))
        self.assertIsNone(re.search(r"\son[a-z]+=", html))


class NoInternetTests(unittest.TestCase):
    """PYT soll nachweislich nichts versenden. Diese Prüfung schlägt an, sobald jemand Netzwerkcode einbaut."""

    FORBIDDEN = (
        "urllib.request", "urllib3", "requests", "httpx", "aiohttp", "ftplib", "smtplib", "poplib",
        "imaplib", "telnetlib", "xmlrpc", "websocket", "paramiko",
    )

    def test_program_imports_no_internet_client(self):
        for path in sorted(PACKAGE.glob("*.py")):
            text = read(path)
            for name in self.FORBIDDEN:
                self.assertIsNone(re.search(r"^\s*(?:import|from)\s+%s\b" % re.escape(name), text, re.M),
                                  f"{path.name} benutzt {name}")

    def test_only_local_address_is_contacted(self):
        # http.client wird nur an zwei Stellen benutzt, beide Male für diesen Computer: um zu prüfen,
        # ob hier schon ein PYT läuft, und um dieses laufende PYT zu beenden (für den Installer).
        users = [path.name for path in sorted(PACKAGE.glob("*.py")) if "http.client" in read(path)]
        self.assertEqual(users, ["server.py"])
        server = read(PACKAGE / "server.py")
        self.assertEqual(re.findall(r"HTTPConnection\(([^,]+),", server), ["HOST", "HOST"])
        self.assertEqual(len(re.findall(r"HTTPS?Connection\(", server)), 2)
        self.assertIn('HOST = "127.0.0.1"', server)

    def test_server_listens_on_local_address_only(self):
        server = read(PACKAGE / "server.py")
        self.assertEqual(re.findall(r"PytHttpServer\(\(([^,]+),", server), ["HOST"])
        self.assertNotIn("0.0.0.0", server)


if __name__ == "__main__":
    unittest.main()
