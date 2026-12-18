"""Die Webseite von PYT und ihre Unterseiten.

PYT ruft diese Adressen nie selbst auf. Die Weboberfläche zeigt sie als Verweise; erst ein Klick
öffnet sie im Browser. Es sind die einzigen Internet-Adressen im ganzen Programm; darüber wacht
tests/test_web.py.
"""

from __future__ import annotations

WEBSITE = "https://punchyourtime.com"

# Sprache der Oberfläche → Seite der Webseite in derselben Sprache
_PAGES = {
    "de": {"website": "/", "imprint": "/impressum.html", "privacy": "/datenschutz.html"},
    "en": {"website": "/en/", "imprint": "/en/imprint.html", "privacy": "/en/privacy.html"},
}


def website_links(language: str) -> dict:
    """Die drei Verweise in der Sprache der Oberfläche. Unbekannte Sprachen bekommen die englischen Seiten."""
    pages = _PAGES.get(language, _PAGES["en"])
    return {name: WEBSITE + path for name, path in pages.items()}
