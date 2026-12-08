"""CSV-Export der Zeitabschnitte.

Das Format ist so gewählt, dass Excel die Datei per Doppelklick richtig öffnet:
UTF-8 mit Kennung (BOM), Datum als JJJJ-MM-TT und das Trennzeichen, das Excel auf diesem
Computer erwartet. Excel richtet sich nach dem «Listentrennzeichen» in den Regionseinstellungen
von Windows: in der Schweiz und in Deutschland der Strichpunkt, in den USA und in Grossbritannien
das Komma. Mit dem falschen Zeichen landet jede Zeile in einer einzigen Spalte.
"""

from __future__ import annotations

import csv
import io
import logging
import sys

from .timeutil import format_hms

log = logging.getLogger("pyt.csvexport")

# Windows: «Listentrennzeichen» des angemeldeten Benutzers (LOCALE_USER_DEFAULT, LOCALE_SLIST).
_LOCALE_USER_DEFAULT = 0x0400
_LOCALE_SLIST = 0x000C


def list_separator(language: str = "de", platform: str | None = None, ask_windows=None) -> str:
    """Das Trennzeichen für die CSV-Datei: das von Windows, sonst eines passend zur Sprache.

    ask_windows ist für die Tests da: eine Funktion, die das Listentrennzeichen liefert.
    """
    fallback = ";" if language == "de" else ","
    platform = sys.platform if platform is None else platform
    if platform != "win32":
        return fallback
    try:
        value = (ask_windows or _windows_list_separator)()
    except Exception:  # noqa: BLE001 - der Export soll deswegen nie scheitern
        log.exception("Das Listentrennzeichen von Windows liess sich nicht lesen")
        return fallback
    # Erlaubt ist ein einzelnes Satzzeichen oder der Tabulator; alles andere könnte die Datei entstellen.
    if isinstance(value, str) and len(value) == 1 and value in ";,\t|:":
        return value
    return fallback


def _windows_list_separator() -> str:
    import ctypes

    buffer = ctypes.create_unicode_buffer(8)
    length = ctypes.windll.kernel32.GetLocaleInfoW(_LOCALE_USER_DEFAULT, _LOCALE_SLIST, buffer, len(buffer))
    return buffer.value if length > 0 else ""

# Beginnt eine Zelle mit einem dieser Zeichen, hält Excel sie für eine Formel.
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _safe(text: str) -> str:
    """Entschärft Texte, die Excel sonst als Formel ausführen würde."""
    if text.startswith(_FORMULA_START):
        return "'" + text
    return text


def build_csv(rows: list, labels: dict, delimiter: str = ";") -> bytes:
    """Erzeugt die CSV-Datei.

    rows      – Ergebnis von Tracker.export_rows
    labels    – Spaltentitel und feste Texte aus der Sprachdatei
    delimiter – Trennzeichen zwischen den Spalten (siehe list_separator)
    """
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter=delimiter, lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    writer.writerow([
        labels["date"],
        labels["start"],
        labels["end"],
        labels["duration"],
        labels["minutes"],
        labels["project"],
        labels["comment"],
        labels["employer"],
    ])
    for row in rows:
        start = row["start"].astimezone()
        end = row["end"].astimezone()
        seconds = int((row["end"] - row["start"]).total_seconds())
        if row["project"]:
            project = row["project"]
        elif row.get("project_missing"):
            project = labels["unknown_project"]
        else:
            project = labels["general"]
        writer.writerow([
            start.strftime("%Y-%m-%d"),
            start.strftime("%H:%M:%S"),
            end.strftime("%H:%M:%S"),
            format_hms(seconds),
            (seconds + 30) // 60,
            _safe(project),
            _safe(row["comment"].replace("\n", " ")),
            _safe(row.get("employer") or ""),
        ])
    return ("﻿" + buffer.getvalue()).encode("utf-8")
