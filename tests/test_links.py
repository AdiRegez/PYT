"""Die Verweise auf die Webseite von PYT.

PYT zeigt drei Verweise: Webseite, Impressum, Datenschutz. Diese Tests halten fest, dass
- die Adressen an genau einer Stelle stehen (pyt/links.py) und zur Sprache der Oberfläche passen,
- das Programm sie nur anzeigt und nie selbst abruft,
- die Oberfläche sie in einem neuen Tab öffnet, ohne dem Ziel etwas über PYT mitzugeben.
"""

from __future__ import annotations

import re
import unittest

from .helpers import ROOT

from pyt.hotkey import parse_combo
from pyt.i18n import LANGUAGES
from pyt.links import WEBSITE, website_links
from pyt.storage import DEFAULT_CONFIG

WEB = ROOT / "web"
PACKAGE = ROOT / "pyt"


def read(path) -> str:
    return path.read_text(encoding="utf-8")


class WebsiteLinkTests(unittest.TestCase):
    def test_every_language_has_the_three_links(self):
        for language in LANGUAGES:
            links = website_links(language)
            self.assertEqual(sorted(links), ["imprint", "privacy", "website"], language)
            for name, address in links.items():
                self.assertTrue(address.startswith(WEBSITE + "/"), f"{language}: {name}")
                self.assertRegex(address, r"^https://[a-z0-9.-]+/[a-z/]*(\.html)?$", f"{language}: {name}")

    def test_links_follow_the_language(self):
        self.assertEqual(website_links("de")["website"], WEBSITE + "/")
        self.assertEqual(website_links("de")["imprint"], WEBSITE + "/impressum.html")
        self.assertEqual(website_links("de")["privacy"], WEBSITE + "/datenschutz.html")
        self.assertEqual(website_links("en")["website"], WEBSITE + "/en/")
        self.assertEqual(website_links("en")["imprint"], WEBSITE + "/en/imprint.html")
        self.assertEqual(website_links("en")["privacy"], WEBSITE + "/en/privacy.html")

    def test_unknown_language_gets_the_english_pages(self):
        self.assertEqual(website_links("fr"), website_links("en"))

    def test_website_is_encrypted_and_has_no_trailing_slash(self):
        self.assertTrue(WEBSITE.startswith("https://"))
        self.assertFalse(WEBSITE.endswith("/"))


class OnlyOnePlaceTests(unittest.TestCase):
    """Die Adresse der Webseite steht an genau einer Stelle. So lässt sich nachprüfen, wohin PYT verweist."""

    LOCAL = re.compile(r"https?://(127\.0\.0\.1|localhost|\{HOST\})")

    def test_only_the_links_module_names_an_internet_address(self):
        named = []
        for path in sorted(PACKAGE.glob("*.py")) + [ROOT / "PYT.pyw"]:
            addresses = [m.group(0) for m in re.finditer(r"https?://[^\s\"')]+", read(path)) if not self.LOCAL.match(m.group(0))]
            if addresses:
                named.append(path.name)
        self.assertEqual(named, ["links.py"])

    def test_interface_does_not_spell_out_the_website(self):
        domain = WEBSITE.split("//")[1]
        for path in sorted(WEB.rglob("*")):
            if path.suffix in (".html", ".css", ".js", ".json", ".svg"):
                self.assertNotIn(domain, read(path), path.name)

    def test_links_module_only_builds_text(self):
        # Kein Import, mit dem sich etwas abrufen liesse: Das Modul setzt nur Zeichenketten zusammen.
        text = read(PACKAGE / "links.py")
        imports = re.findall(r"^\s*(?:import|from)\s+(\S+)", text, re.M)
        self.assertEqual(imports, ["__future__"])


class InterfaceTests(unittest.TestCase):
    def test_footer_links_open_in_a_new_tab_without_referrer(self):
        html = read(WEB / "index.html")
        anchors = re.findall(r"<a\b[^>]*data-link=\"([a-z]+)\"[^>]*>", html)
        self.assertEqual(anchors, ["website", "imprint", "privacy"])
        for tag in re.findall(r"<a\b[^>]*data-link=[^>]*>", html):
            self.assertIn('target="_blank"', tag)
            self.assertIn('rel="noopener noreferrer"', tag)
            self.assertNotIn("href=", tag)  # die Adresse setzt das Skript aus der Antwort des Programms

    def test_footer_stays_hidden_until_the_program_answers(self):
        html = read(WEB / "index.html")
        self.assertRegex(html, r'<footer class="colophon" id="colophon"[^>]*\bhidden>')

    def test_settings_links_open_in_a_new_tab_without_referrer(self):
        script = read(WEB / "js" / "views" / "settings.js")
        self.assertIn("target: '_blank', rel: 'noopener noreferrer'", script)


class DefaultShortcutTests(unittest.TestCase):
    """Webseite und Anleitungen nennen dieses Kürzel; darum ist es hier festgehalten."""

    def test_default_keyboard_shortcut(self):
        self.assertEqual(DEFAULT_CONFIG["hotkey_secondary"], "Ctrl+Alt+Shift+P")
        self.assertEqual(parse_combo(DEFAULT_CONFIG["hotkey_secondary"]).label, "Ctrl+Alt+Shift+P")

    def test_default_pedal_key_differs_from_the_shortcut(self):
        self.assertEqual(DEFAULT_CONFIG["hotkey_primary"], "F13")
        self.assertNotEqual(parse_combo(DEFAULT_CONFIG["hotkey_primary"]), parse_combo(DEFAULT_CONFIG["hotkey_secondary"]))


if __name__ == "__main__":
    unittest.main()
