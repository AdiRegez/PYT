"""Texte der Oberfläche.

Alle sichtbaren Texte stehen in web/lang/<sprache>.json. Dieselbe Datei wird
vom Programmfenster (Python) und von der Weboberfläche (JavaScript) benutzt.
Eine Übersetzung ist damit eine einzige zusätzliche Datei.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

log = logging.getLogger("pyt.i18n")

FALLBACK_LANGUAGE = "de"


class _Safe(dict):
    """Lässt unbekannte Platzhalter stehen, statt einen Fehler auszulösen."""

    def __missing__(self, key):
        return "{" + key + "}"


class I18n:
    def __init__(self, lang_dir, language: str = FALLBACK_LANGUAGE):
        self.lang_dir = Path(lang_dir)
        self.language = language
        self.strings = self._load(FALLBACK_LANGUAGE)
        if language != FALLBACK_LANGUAGE:
            self.strings.update(self._load(language))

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
