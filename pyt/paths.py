"""Wo PYT seine Dateien findet und ablegt."""

from __future__ import annotations

import os
import sys
from pathlib import Path



def locate() -> tuple:
    """Findet den Ordner des Programms und den der Weboberfläche.

    Aus dem Quelltext gestartet, ist der Programmordner der, in dem PYT.pyw liegt.
    Als fertiges Windows-Programm (PYT.exe) ist es der Ordner der exe-Datei; die Dateien
    der Weboberfläche liegen dann im mitgelieferten Paket.
    """
    if getattr(sys, "frozen", False):
        program = Path(sys.executable).resolve().parent
        bundle = Path(getattr(sys, "_MEIPASS", program))
        return program, bundle / "web"
    program = Path(__file__).resolve().parent.parent
    return program, program / "web"


# Ordner des Programms (dort liegt PYT.pyw oder PYT.exe) und Dateien der Weboberfläche.
PROGRAM_DIR, WEB_DIR = locate()


def default_data_dir() -> Path:
    """Der Datenordner.

    Reihenfolge:
    1. Umgebungsvariable PYT_DATA_DIR
    2. ein Ordner "data" neben dem Programm (tragbare Installation, z. B. auf einem USB-Stick)
    3. ein Ordner im Benutzerordner des Betriebssystems

    Unter Windows ist das der Ordner "PYT-Daten" direkt im Benutzerordner
    (C:\\Users\\<Name>\\PYT-Daten). Zwei naheliegende Orte scheiden aus:

    - "Dokumente" und "Desktop" werden oft von OneDrive in eine Cloud kopiert.
    - AppData wird für ein Python aus dem Microsoft Store von Windows in einen
      versteckten Ordner umgeleitet, der mit jeder Python-Version wechselt und
      beim Deinstallieren von Python gelöscht wird.
    """
    override = os.environ.get("PYT_DATA_DIR")
    if override:
        return Path(override).expanduser()
    portable = PROGRAM_DIR / "data"
    if portable.is_dir():
        return portable
    if sys.platform == "win32":
        return Path.home() / "PYT-Daten"
    if sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
    else:
        base = os.environ.get("XDG_DATA_HOME")
        root = Path(base) if base else Path.home() / ".local" / "share"
    return root / "PYT"
