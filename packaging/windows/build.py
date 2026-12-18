"""Baut PYT für Windows: das fertige Programm (PYT.exe), den Installer und eine tragbare Fassung.

Gedacht für Windows, mit dem Python von python.org. Am einfachsten über
«Setup-bauen.bat» (Doppelklick). Von Hand:

    py -m pip install pyinstaller
    py packaging\\windows\\build.py

Das Skript macht nacheinander:

1. die automatischen Tests laufen lassen (bricht ab, wenn einer scheitert),
2. PYT mit PyInstaller zu einem Ordner mit PYT.exe verpacken; Python ist darin enthalten,
   auf dem Zielcomputer muss also nichts installiert sein,
3. das verpackte Programm ausprobieren: Selbstprüfung, dann ein echter Start mit Fenster und
   Webserver in einem Wegwerf-Ordner und das Beenden über «PYT.exe --quit»,
4. die Lizenztexte dazulegen,
5. mit NSIS (makensis) daraus die Setup-Datei bauen,
6. denselben Ordner als ZIP ablegen («portable», tragbar: entpacken und starten, ohne Einrichtung).

Ergebnis im Ordner «dist» neben PYT.pyw:

    PYT-Setup-<Version>.exe
    PYT-<Version>-windows-portable.zip

Fehlt NSIS, entstehen trotzdem der Programmordner und die tragbare Fassung; das Skript sagt,
wie NSIS zu bekommen ist.
"""

from __future__ import annotations

import argparse
import http.client
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BUILD = ROOT / "build"
DIST = ROOT / "dist"
AUTHOR = "Adrian Regez"

THIRD_PARTY = """PYT enthält in dieser Windows-Fassung Software Dritter. Ihre Lizenzen erlauben die Weitergabe.
Die vollständigen Lizenztexte liegen im Ordner «lizenzen» neben dieser Datei.

Python (python.org)
    Python Software Foundation License Version 2. © Python Software Foundation.
    Volltext: lizenzen\\python-LICENSE.txt

Weitere Bibliotheken, die zu Python gehören (je nach Python-Version): zlib, bzip2, liblzma (XZ Utils),
libffi, OpenSSL (Apache License 2.0), SQLite (gemeinfrei), expat, mpdecimal, dazu die Laufzeit
von Microsoft Visual C++ (vcruntime140.dll).
    Ihre Lizenztexte stehen ebenfalls in lizenzen\\python-LICENSE.txt.

Tcl/Tk (zeichnet das Programmfenster)
    Tcl/Tk License (BSD-artig). © Regents of the University of California, Sun Microsystems,
    Scriptics, ActiveState und andere.
    Volltext: in lizenzen\\python-LICENSE.txt (Python für Windows führt Tcl und Tk dort auf),
    je nach Python zusätzlich lizenzen\\tcl-license.terms und lizenzen\\tk-license.terms

PyInstaller (startet das verpackte Programm)
    GPL 2.0 mit Ausnahme für den Startcode: Verpackte Programme dürfen unter beliebiger Lizenz
    weitergegeben werden. https://pyinstaller.org/en/stable/license.html

Schriften der Weboberfläche und des Programmfensters
    Figtree, © 2022 The Figtree Project Authors.
    PYT Display und PYT Counter: umgewandelte Fassungen der Lilita One, © 2011 Juan Montoreano.
    SIL Open Font License 1.1. Volltexte: lizenzen\\Figtree-OFL.txt und lizenzen\\Lilita-OFL.txt

Installer
    Die Setup-Datei ist mit NSIS (Nullsoft Scriptable Install System) gebaut, zlib-Lizenz.


------------------------------------------------------------------------------------------------
English
------------------------------------------------------------------------------------------------

This Windows edition of PYT contains third-party software. Their licenses permit redistribution.
The full license texts are in the folder "lizenzen" next to this file.

Python (python.org)
    Python Software Foundation License Version 2. © Python Software Foundation.
    Full text: lizenzen\\python-LICENSE.txt

Further libraries that belong to Python (depending on the Python version): zlib, bzip2, liblzma (XZ Utils),
libffi, OpenSSL (Apache License 2.0), SQLite (public domain), expat, mpdecimal, plus the
Microsoft Visual C++ runtime (vcruntime140.dll).
    Their license texts are in lizenzen\\python-LICENSE.txt as well.

Tcl/Tk (draws the program window)
    Tcl/Tk License (BSD style). © Regents of the University of California, Sun Microsystems,
    Scriptics, ActiveState and others.
    Full text: in lizenzen\\python-LICENSE.txt (Python for Windows lists Tcl and Tk there),
    depending on the Python version also lizenzen\\tcl-license.terms and lizenzen\\tk-license.terms

PyInstaller (starts the packaged program)
    GPL 2.0 with an exception for the bootloader: packaged programs may be distributed under any
    license. https://pyinstaller.org/en/stable/license.html

Fonts of the web interface and the program window
    Figtree, © 2022 The Figtree Project Authors.
    PYT Display and PYT Counter: converted versions of Lilita One, © 2011 Juan Montoreano.
    SIL Open Font License 1.1. Full texts: lizenzen\\Figtree-OFL.txt and lizenzen\\Lilita-OFL.txt

Installer
    The setup file is built with NSIS (Nullsoft Scriptable Install System), zlib license.
"""


def say(text: str) -> None:
    print(text, flush=True)


def version() -> str:
    text = (ROOT / "pyt" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__ = "([^"]+)"', text).group(1)


def windows_number(number: str) -> str:
    """Die rein numerische Version, die Windows für exe-Datei und Installer verlangt.

    Python schreibt Vorabversionen wie «2.1.0b3» (Beta 3) oder «2.1.0rc1». Windows kennt nur Zahlen;
    dort steht dann «2.1.0». Name der Setup-Datei und Anzeige behalten die volle Version.
    """
    match = re.match(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?", number)
    if not match:
        raise SystemExit(f"Die Versionsnummer «{number}» beginnt nicht mit einer Zahl.")
    return ".".join(part or "0" for part in match.groups())


def run(command: list, **options) -> None:
    say("  > " + " ".join(str(part) for part in command))
    subprocess.run(command, check=True, **options)


def run_tests() -> None:
    say("\n[1/6] Automatische Tests (dabei blitzen kurz Fenster auf)")
    try:
        run([sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "tests"), "-t", str(ROOT)], cwd=ROOT)
    except subprocess.CalledProcessError:
        raise SystemExit(
            "\nAbgebrochen: Mindestens ein Test ist gescheitert (siehe oben).\n"
            "Trotzdem bauen:  Setup-bauen.bat --skip-tests"
        ) from None


def version_file(number: str) -> Path:
    """Angaben, die Windows unter Eigenschaften → Details zur exe-Datei zeigt."""
    parts = tuple(int(part) for part in windows_number(number).split(".")) + (0,)
    strings = {
        "CompanyName": AUTHOR,
        "FileDescription": "PYT – Punch Your Time",
        "FileVersion": number,
        "InternalName": "PYT",
        "LegalCopyright": f"© 2026 {AUTHOR}, MIT-Lizenz",
        "OriginalFilename": "PYT.exe",
        "ProductName": "PYT – Punch Your Time",
        "ProductVersion": number,
    }
    rows = ",\n        ".join(f"StringStruct({key!r}, {value!r})" for key, value in strings.items())
    text = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={parts}, prodvers={parts}, mask=0x3f, flags=0x0, OS=0x40004,
    fileType=0x1, subtype=0x0, date=(0, 0)
  ),
  kids=[
    StringFileInfo([StringTable('040704B0', [
        {rows}
    ])]),
    VarFileInfo([VarStruct('Translation', [1031, 1200])])
  ]
)
"""
    path = BUILD / "version_info.txt"
    path.write_text(text, encoding="utf-8")
    return path


def freeze(number: str) -> Path:
    say("\n[2/6] PYT verpacken (PyInstaller)")
    if importlib.util.find_spec("PyInstaller") is None:
        raise SystemExit(
            "PyInstaller fehlt. Installiere es mit:\n    py -m pip install pyinstaller\n"
            "und starte dieses Skript noch einmal."
        )
    target = BUILD / "dist"
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--log-level", "WARN",
        "--name", "PYT", "--windowed",
        "--add-data", f"{ROOT / 'web'}{os.pathsep}web",
        "--distpath", str(target), "--workpath", str(BUILD / "work"), "--specpath", str(BUILD),
    ]
    if sys.platform == "win32":
        command += ["--icon", str(ROOT / "web" / "img" / "pyt.ico"), "--version-file", str(version_file(number))]
    command.append(str(ROOT / "PYT.pyw"))
    run(command, cwd=ROOT)
    return target / "PYT"


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def fetch(port: int, path: str, timeout: float = 2.0) -> tuple:
    """Fragt das probeweise gestartete PYT auf diesem Computer (127.0.0.1). Ergebnis: (Status, Inhalt)."""
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def trial_run(program: Path) -> None:
    """Probiert das verpackte Programm aus, bevor daraus eine Setup-Datei wird."""
    say("\n[3/6] Probelauf des verpackten Programms (das Programmfenster erscheint für einen Augenblick)")
    work = Path(tempfile.mkdtemp(prefix="pyt-probelauf-"))
    try:
        # a) Selbstprüfung: Dateien, Zeiterfassung, Zeichnen, Programmfenster
        report = work / "bericht.txt"
        result = subprocess.run(
            [str(program), "--self-check", str(report)], timeout=180,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        text = report.read_text(encoding="utf-8") if report.is_file() else ""
        for line in text.splitlines():
            say("    " + line)
        if result.returncode != 0 or not text:
            raise SystemExit(
                "\nAbgebrochen: Die Selbstprüfung des verpackten Programms ist gescheitert"
                + ("." if text else " (es hat keinen Bericht geschrieben).")
                + "\nOhne diese Probe bauen:  Setup-bauen.bat --skip-check"
            )

        # b) Echter Start in einem Wegwerf-Ordner: Fenster, Webserver, Seite, Beenden
        port, data = free_port(), work / "daten"
        process = subprocess.Popen([str(program), "--no-browser", "--data", str(data), "--port", str(port)])
        problems = []
        status = None
        try:
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline and process.poll() is None:
                try:
                    code, body = fetch(port, "/api/status")
                    candidate = json.loads(body.decode("utf-8")) if code == 200 else None
                except (OSError, ValueError):
                    candidate = None
                # «off» heisst: Der Webserver läuft schon, das Fenster wird noch aufgebaut.
                if candidate and candidate.get("window") != "off":
                    status = candidate
                    break
                time.sleep(0.3)
            if status is None:
                problems.append("PYT hat nach dem Start nicht geantwortet")
            else:
                say(f"    gestartet: PYT {status.get('version')}, Programmfenster: {status.get('window')}")
                if status.get("window") == "failed":
                    problems.append("das Programmfenster liess sich nicht öffnen")
                page = fetch(port, "/")[1]
                style = fetch(port, "/css/pyt.css")[0]
                if b"<title>" not in page or style != 200:
                    problems.append("die Weboberfläche wird nicht ausgeliefert")
                else:
                    say("    Weboberfläche wird ausgeliefert")
                stopped = subprocess.run([str(program), "--quit", "--port", str(port)], timeout=60).returncode
                try:
                    process.wait(timeout=20)
                    say("    mit «--quit» sauber beendet")
                except subprocess.TimeoutExpired:
                    problems.append(f"PYT hat sich auf «--quit» nicht beendet (Rückgabewert {stopped})")
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)
        log_file = data / "pyt.log"
        if log_file.is_file():
            noted = [line for line in log_file.read_text(encoding="utf-8", errors="replace").splitlines()
                     if re.search(r" (WARNING|ERROR|CRITICAL) ", line)]
            for line in noted[:20]:
                say("    Protokoll: " + line)
        if status and status.get("window") == "plain":
            say("    Hinweis: Das Programmfenster erscheint in schlichter Form. PYT funktioniert trotzdem;\n"
                "    die Zeilen «Protokoll:» oben sagen, woran es lag.")
        if problems:
            raise SystemExit(
                "\nAbgebrochen: " + "; ".join(problems) + "."
                "\nOhne diese Probe bauen:  Setup-bauen.bat --skip-check"
            )
    finally:
        shutil.rmtree(work, ignore_errors=True)


def python_license() -> Path | None:
    """Der Lizenztext des Python, mit dem gebaut wird. Unter Windows enthält er auch die Lizenzen
    der mitgelieferten Bibliotheken (OpenSSL, libffi, Tcl/Tk, zlib, bzip2, expat, ...)."""
    version = f"python{sys.version_info.major}.{sys.version_info.minor}"
    for base in {Path(sys.base_prefix), Path(sys.prefix)}:
        for candidate in (base / "LICENSE.txt", base / "LICENSE", base / "lib" / version / "LICENSE.txt"):
            if candidate.is_file():
                return candidate
    return None


# Lizenztext von Tcl 8.6 aus dem Tcl-Projekt (github.com/tcltk/tcl, Tag core-8-6-15). Python für Windows
# bringt den Text von Tk mit, den von Tcl nicht immer; dann nimmt der Bau diese Abschrift.
TCL_LICENSE_COPY = ROOT / "packaging" / "windows" / "tcl-license.terms"


def tcl_tk_licenses() -> dict[str, Path]:
    """Die Lizenzdateien von Tcl und Tk, so wie sie zum benutzten Python gehören."""
    found: dict[str, Path] = {}
    try:
        import tkinter
        interpreter = tkinter.Tcl()
        folders = {"tcl": interpreter.eval("info library")}
        try:
            interpreter.eval("package require Tk")
            folders["tk"] = interpreter.eval("set tk_library")
        except tkinter.TclError:
            pass  # ohne Anzeige lädt Tk nicht; dann sucht der Weg unten weiter
    except Exception:
        folders = {}
    for name, folder in folders.items():
        candidate = Path(folder) / "license.terms"
        if candidate.is_file():
            found[name] = candidate
    for name in ("tcl", "tk"):
        if name not in found:
            for candidate in sorted(Path(sys.base_prefix).glob(f"tcl/{name}8*/license.terms")):
                found[name] = candidate
    return found


def add_licenses(payload: Path) -> list[str]:
    """Legt die Lizenz von PYT und die vollständigen Lizenztexte aller mitgelieferten Teile dazu.

    Gibt die Texte zurück, die nicht gefunden wurden (dann muss jemand vor der Weitergabe nachhelfen).
    """
    say("\n[4/6] Lizenztexte dazulegen")
    shutil.copyfile(ROOT / "LICENSE", payload / "LIZENZ.txt")
    (payload / "LIZENZEN-DRITTER.txt").write_text(THIRD_PARTY, encoding="utf-8")
    folder = payload / "lizenzen"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
    missing = []
    source = python_license()
    python_text = ""
    if source:
        shutil.copyfile(source, folder / "python-LICENSE.txt")
        python_text = source.read_text(encoding="utf-8", errors="replace")
        say(f"    Python:  {source}")
    else:
        missing.append("python-LICENSE.txt (Lizenz von Python und seinen Bibliotheken)")
    # Python für Windows hängt die Lizenzen von Tcl und Tk an seine LICENSE.txt an. Der Satz ist dort
    # umbrochen («... University of» / «California ...»), darum ohne Zeilenumbrüche vergleichen.
    tcl_tk_in_python = "Regents of the University of California" in " ".join(python_text.split())
    terms = tcl_tk_licenses()
    for name in ("tcl", "tk"):
        if name in terms:
            shutil.copyfile(terms[name], folder / f"{name}-license.terms")
            say(f"    {name.capitalize()}:     {terms[name]}")
        elif tcl_tk_in_python:
            say(f"    {name.capitalize()}:     in python-LICENSE.txt enthalten")
        elif name == "tcl" and TCL_LICENSE_COPY.is_file():
            shutil.copyfile(TCL_LICENSE_COPY, folder / "tcl-license.terms")
            say(f"    Tcl:     {TCL_LICENSE_COPY.relative_to(ROOT)} (Abschrift aus dem Tcl-Projekt)")
        else:
            missing.append(f"{name}-license.terms (Lizenz von {name.capitalize()})")
    for font_license in ("Figtree-OFL.txt", "Lilita-OFL.txt"):
        shutil.copyfile(ROOT / "web" / "fonts" / font_license, folder / font_license)
    for item in missing:
        say(f"    Achtung, nicht gefunden: {item}")
    return missing


def website() -> str:
    """Die Adresse der Webseite von PYT, wie sie in pyt/links.py steht (dort ohne Schrägstrich am Ende)."""
    text = (ROOT / "pyt" / "links.py").read_text(encoding="utf-8")
    return re.search(r'^WEBSITE = "(https://[^"]+)"', text, re.M).group(1) + "/"


def find_makensis() -> str | None:
    found = shutil.which("makensis")
    if found:
        return found
    for variable in ("ProgramFiles(x86)", "ProgramFiles"):
        base = os.environ.get(variable)
        if base and (Path(base) / "NSIS" / "makensis.exe").is_file():
            return str(Path(base) / "NSIS" / "makensis.exe")
    return None


def build_installer(payload: Path, number: str) -> Path | None:
    say("\n[5/6] Setup-Datei bauen (NSIS)")
    makensis = find_makensis()
    if makensis is None:
        say(
            "  NSIS wurde nicht gefunden. Ohne NSIS entsteht keine Setup-Datei.\n"
            "  So bekommst du es: in einer Eingabeaufforderung\n"
            "      winget install NSIS.NSIS\n"
            "  eingeben (oder von https://nsis.sourceforge.io laden) und dieses Skript noch einmal starten."
        )
        return None
    output = DIST / f"PYT-Setup-{number}.exe"
    define = "/D" if sys.platform == "win32" else "-D"
    switch = "/" if sys.platform == "win32" else "-"
    command = [
        # Das Skript ist UTF-8; ohne diese Angabe liest makensis unter Windows Umlaute falsch.
        makensis, f"{switch}INPUTCHARSET", "UTF8", f"{switch}V2",
        f"{define}VERSION={number}", f"{define}VERSION_NUMBER={windows_number(number)}",
        f"{define}PAYLOAD={payload}", f"{define}OUTFILE={output}",
        f"{define}ASSETS={ROOT / 'web' / 'img'}",
        # Die Webseite für den Eintrag unter «Apps», aus derselben Stelle wie im Programm.
        f"{define}WEBSITE={website()}",
    ]
    for name, key in (("installer-seite.bmp", "WIZARD_IMAGE"), ("installer-kopf.bmp", "HEADER_IMAGE")):
        if (HERE / name).is_file():
            command.append(f"{define}{key}={HERE / name}")
    command.append(str(HERE / "installer.nsi"))
    run(command, cwd=HERE)
    return output


def build_portable(payload: Path, number: str) -> Path:
    say("\n[6/6] Tragbare Fassung (ZIP)")
    output = DIST / f"PYT-{number}-windows-portable.zip"
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(payload.rglob("*")):
            if path.is_file():
                archive.write(path, Path("PYT") / path.relative_to(payload))
        # Ein Ordner «data» neben PYT.exe: Damit bleiben die Zeiten im selben Ordner (z. B. auf einem USB-Stick).
        archive.writestr("PYT/data/README.txt", (
            "In diesem Ordner speichert die tragbare Fassung von PYT deine Zeiten.\r\n"
            "Löschst du den Ordner «data», speichert PYT stattdessen im Ordner «PYT-Daten» in deinem Benutzerordner.\r\n"
            "\r\n"
            "The portable edition of PYT stores your times in this folder.\r\n"
            "If you delete the folder \"data\", PYT stores them in the folder \"PYT-Daten\" in your user folder instead.\r\n"
        ))
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description="Baut PYT.exe, die Setup-Datei und die tragbare Fassung.")
    parser.add_argument("--skip-tests", action="store_true", help="die automatischen Tests überspringen")
    parser.add_argument("--skip-check", action="store_true", help="den Probelauf des verpackten Programms überspringen")
    parser.add_argument("--payload", metavar="ORDNER", help="schon verpacktes Programm verwenden (überspringt PyInstaller)")
    parser.add_argument("--other-platform", action="store_true", help="nur zum Ausprobieren des Skripts ausserhalb von Windows")
    parser.add_argument("--strict", action="store_true",
                        help="abbrechen, wenn ein Lizenztext oder NSIS fehlt (für den Bau auf GitHub)")
    args = parser.parse_args()

    number = version()
    say(f"PYT {number} für Windows bauen")
    say(f"Python {sys.version.split()[0]} unter {sys.platform}")
    if sys.platform != "win32" and not (args.payload or args.other_platform):
        raise SystemExit("PYT.exe lässt sich nur unter Windows verpacken. (Zum Ausprobieren: --other-platform)")
    BUILD.mkdir(exist_ok=True)
    DIST.mkdir(exist_ok=True)

    if not args.skip_tests:
        run_tests()
    payload = Path(args.payload).resolve() if args.payload else freeze(number)
    name = "PYT.exe" if sys.platform == "win32" or args.payload else "PYT"
    if not (payload / name).is_file():
        raise SystemExit(f"Im Ordner {payload} fehlt {name}.")
    if not args.skip_check:
        trial_run(payload / name)
    missing_licenses = add_licenses(payload)
    if args.strict and missing_licenses:
        sys.stdout.flush()
        raise SystemExit("\nAbgebrochen: Lizenztexte fehlen: " + ", ".join(missing_licenses))
    installer = build_installer(payload, number)
    if args.strict and installer is None:
        raise SystemExit("\nAbgebrochen: Ohne NSIS entsteht keine Setup-Datei.")
    portable = build_portable(payload, number)

    say("\nFertig.")
    if installer:
        say(f"  Setup-Datei:       {installer}")
    say(f"  Tragbare Fassung:  {portable}")
    say(f"  Programmordner:    {payload}")
    if missing_licenses:
        say("\nAchtung: Diese Lizenztexte fehlen im Programmordner. Vor der Weitergabe bitte von Hand in den")
        say(f"Ordner {payload / 'lizenzen'} legen und neu bauen:")
        for item in missing_licenses:
            say(f"  - {item}")
    return 0 if installer else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except subprocess.CalledProcessError as error:
        say(f"\nAbgebrochen: Der Schritt oben ist fehlgeschlagen (Rückgabewert {error.returncode}).")
        sys.exit(1)
