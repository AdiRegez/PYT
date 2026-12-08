"""Texte der Oberfläche.

Alle sichtbaren Texte stehen in web/lang/<sprache>.json. Dieselbe Datei wird
vom Programmfenster (Python) und von der Weboberfläche (JavaScript) benutzt.
Eine Übersetzung ist damit eine einzige zusätzliche Datei (und ein Eintrag in LANGUAGES).

Welche Sprache gilt, steht in den Einstellungen: «auto» folgt der Sprache des Computers,
sonst gilt die gewählte. Fehlt einer Übersetzung ein Text, erscheint er auf Deutsch.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path

log = logging.getLogger("pyt.i18n")

FALLBACK_LANGUAGE = "de"
# Die vorhandenen Übersetzungen. Jede hat eine Datei web/lang/<kürzel>.json.
LANGUAGES = ("de", "en")
# Einstellung «Sprache des Computers».
AUTO = "auto"
# Was gilt, wenn der Computer keine der vorhandenen Sprachen spricht.
INTERNATIONAL = "en"

# Kennung der Sprache Deutsch in den Sprachnummern von Windows (LANG_GERMAN).
_WINDOWS_GERMAN = 0x07


def system_language(platform: str | None = None, environ=None, windows_language=None) -> str:
    """Die Sprache des Computers, soweit PYT sie spricht: Deutsch, sonst Englisch.

    Unter Windows zählt die Anzeigesprache des Benutzerkontos, anderswo die üblichen
    Umgebungsvariablen (LC_ALL, LC_MESSAGES, LANG). Die Parameter sind für die Tests da.
    """
    platform = sys.platform if platform is None else platform
    if platform == "win32":
        try:
            if windows_language is None:
                import ctypes

                windows_language = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            # Die unteren zehn Bit nennen die Sprache, die oberen die Region (Schweiz, Österreich …).
            return "de" if int(windows_language) & 0x3FF == _WINDOWS_GERMAN else INTERNATIONAL
        except Exception:  # noqa: BLE001 - die Sprache darf den Start nie verhindern
            log.exception("Die Sprache von Windows liess sich nicht feststellen")
            return INTERNATIONAL
    environ = os.environ if environ is None else environ
    for name in ("LC_ALL", "LC_MESSAGES", "LANG"):
        value = str(environ.get(name) or "").strip().lower()
        if value:
            return "de" if value.startswith("de") else INTERNATIONAL
    return INTERNATIONAL


def resolve_language(choice) -> str:
    """Macht aus der Einstellung («auto», «de», «en») die Sprache, die tatsächlich gilt."""
    if choice in LANGUAGES:
        return choice
    return system_language()


class _Safe(dict):
    """Lässt unbekannte Platzhalter stehen, statt einen Fehler auszulösen."""

    def __missing__(self, key):
        return "{" + key + "}"


class I18n:
    def __init__(self, lang_dir, language: str = FALLBACK_LANGUAGE):
        self.lang_dir = Path(lang_dir)
        self.language = FALLBACK_LANGUAGE
        self.strings: dict = {}
        self.set_language(language)

    def set_language(self, language: str) -> None:
        """Wechselt die Sprache, auch im laufenden Betrieb.

        Fenster und Server teilen sich dieses eine Objekt: Nach dem Wechsel liefert t() überall
        die neue Sprache. Eine unbekannte Sprache wird zu Deutsch.
        """
        if language not in LANGUAGES:
            language = FALLBACK_LANGUAGE
        strings = self._load(FALLBACK_LANGUAGE)
        if language != FALLBACK_LANGUAGE:
            strings.update(self._load(language))
        # In einem Schritt ersetzen: Ein anderer Thread sieht entweder alle alten oder alle neuen Texte.
        self.strings = strings
        self.language = language

    def _load(self, language: str) -> dict:
        path = self.lang_dir / f"{language}.json"
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            log.exception("Sprachdatei %s konnte nicht gelesen werden", path)
            return {}
        return {key: value for key, value in data.items() if isinstance(value, str)}

    def t(self, key: str, **params) -> str:
        """Text zu einem Schlüssel. Platzhalter wie {name} werden ersetzt."""
        text = self.strings.get(key, key)
        if params:
            try:
                return text.format_map(_Safe(params))
            except (ValueError, IndexError):
                return text
        return text
