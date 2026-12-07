"""CSV-Export der Zeitabschnitte.

Das Format ist so gewählt, dass Excel die Datei per Doppelklick richtig öffnet:
Strichpunkt als Trennzeichen, UTF-8 mit Kennung (BOM), Datum als JJJJ-MM-TT.
"""

from __future__ import annotations

import csv
import io

from .timeutil import format_hms

# Beginnt eine Zelle mit einem dieser Zeichen, hält Excel sie für eine Formel.
_FORMULA_START = ("=", "+", "-", "@", "\t", "\r")


def _safe(text: str) -> str:
    """Entschärft Texte, die Excel sonst als Formel ausführen würde."""
    if text.startswith(_FORMULA_START):
        return "'" + text
    return text


def build_csv(rows: list, labels: dict) -> bytes:
    """Erzeugt die CSV-Datei.

    rows   – Ergebnis von Tracker.export_rows
    labels – Spaltentitel und feste Texte aus der Sprachdatei
    """
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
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
