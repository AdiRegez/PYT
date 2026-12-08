"""Selbstprüfung: Ist alles da, was PYT zum Laufen braucht?

Gedacht vor allem für die verpackte PYT.exe. Nach dem Verpacken ruft das Bauskript

    PYT.exe --self-check bericht.txt

auf. PYT prüft dann seine Dateien, die Zeiterfassung (in einem Wegwerf-Ordner), das Zeichnen
und das Programmfenster, schreibt einen kurzen Bericht und beendet sich. An den echten Daten
ändert die Prüfung nichts, und sie greift nicht aufs Netz zu.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

from . import __version__, look
from .paths import WEB_DIR

NEEDED_FILES = (
    "index.html", "css/pyt.css", "js/app.js", "lang/de.json", "lang/en.json", "img/logo-mark.svg", "img/pyt.ico",
    "fonts/figtree-latin-variable.woff2", "fonts/pyt-display.woff2",
    "img/favicon.svg", "img/mascot-dance.svg", "img/mascot-point.svg", "img/mascot-point-64.png",
    # Symbole für «eingestempelt»: Fenster mit grünem Handschuh, Lämpchen in der Taskleiste
    "img/pyt-running.ico", "img/icon-running-64.png", "img/taskbar-running.ico",
) + tuple(f"fonts/{name}" for name in look.FONT_FILES)


def _files() -> str:
    missing = [name for name in NEEDED_FILES if not (WEB_DIR / name).is_file()]
    if missing:
        raise FileNotFoundError("es fehlen: " + ", ".join(missing))
    texts = json.loads((WEB_DIR / "lang" / "de.json").read_text(encoding="utf-8"))
    english = json.loads((WEB_DIR / "lang" / "en.json").read_text(encoding="utf-8"))
    untranslated = sorted(set(texts) - set(english))
    if untranslated:
        raise ValueError("ohne englische Übersetzung: " + ", ".join(untranslated[:5]))
    return f"{len(NEEDED_FILES)} Dateien, {len(texts)} Texte in 2 Sprachen, Ordner {WEB_DIR}"


def _tracking() -> str:
    from .core import Tracker
    from .storage import Store

    folder = Path(tempfile.mkdtemp(prefix="pyt-pruefung-"))
    try:
        tracker = Tracker(Store(folder))
        tracker.toggle("window")
        running = tracker.status()["running"] is not None
        tracker.toggle("window")
        stopped = tracker.status()["running"] is None
        if not (running and stopped):
            raise RuntimeError("Ein- und Ausstempeln hat nicht gewirkt")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return "ein- und ausgestempelt"


def _drawing() -> bytes:
    key = look.KeyLook(
        width=160, height=48, radius=18, line_width=2.5, depth=6, sink=0,
        face=look.LIGHT.butter, line=look.LIGHT.key_line, slab=look.LIGHT.slab, background=look.LIGHT.page,
    )
    data = look.key_png(key)
    if not data.startswith(b"\x89PNG"):
        raise RuntimeError("kein Bild entstanden")
    return data


def _window(image: bytes) -> str:
    import base64
    import tkinter as tk
    import tkinter.font as tkfont

    from . import window

    window._prepare_windows()
    window._load_fonts(WEB_DIR / "fonts")
    root = tk.Tk()
    try:
        root.withdraw()
        photo = tk.PhotoImage(master=root, data=base64.b64encode(image))
        if photo.width() != 160:
            raise RuntimeError("das gezeichnete Bild liess sich nicht anzeigen")
        families = set(tkfont.families(root))
        fonts = all(name in families for name in look.FONT_FILES.values())
        notes = [f"Tk {root.tk.call('info', 'patchlevel')}", "eigene Schriften: " + ("ja" if fonts else "nein (Ersatzschrift)")]
        if sys.platform == "win32":
            probe = tk.Toplevel(root)
            probe.withdraw()
            try:
                probe.attributes("-transparentcolor", look.CLEAR)
                notes.append("runde Ecken der Einblendungen: ja")
            except tk.TclError:
                notes.append("runde Ecken der Einblendungen: nein (eckiger Rahmen)")
            probe.destroy()
    finally:
        root.destroy()
    return ", ".join(notes)


def run(target: str | None = None) -> int:
    """Führt die Prüfung aus. target: Datei für den Bericht (None oder «-»: nur Bildschirm). 0 = alles in Ordnung."""
    frozen = bool(getattr(sys, "frozen", False))
    lines = [f"PYT {__version__}, Python {sys.version.split()[0]}, {sys.platform}" + (", verpackt" if frozen else "")]
    problems = 0
    image = b""

    def check(name: str, function) -> None:
        nonlocal problems
        try:
            detail = function()
        except Exception as error:
            problems += 1
            lines.append(f"FEHLER  {name}: {type(error).__name__}: {error}")
        else:
            lines.append(f"ok      {name}" + (f": {detail}" if isinstance(detail, str) and detail else ""))

    def drawing() -> str:
        nonlocal image
        image = _drawing()
        return f"{len(image)} Bytes"

    check("Dateien der Weboberfläche", _files)
    check("Zeiterfassung (Probe in einem Wegwerf-Ordner)", _tracking)
    check("Zeichnen der Tasten", drawing)
    check("Programmfenster", lambda: _window(image or _drawing()))
    lines.append("Ergebnis: alles in Ordnung" if not problems else f"Ergebnis: {problems} Problem(e)")

    report = "\n".join(lines) + "\n"
    if target and target != "-":
        try:
            Path(target).write_text(report, encoding="utf-8")
        except OSError:
            problems += 1
    try:
        print(report, end="")
    except (OSError, ValueError, UnicodeError):
        pass  # ohne Konsole
    return 0 if not problems else 1
