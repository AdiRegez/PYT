"""PYT – Punch Your Time.

Diese Datei startet das Programm. Die Endung .pyw sorgt unter Windows dafür,
dass kein schwarzes Konsolenfenster erscheint.

© 2026 Adrian Regez. Freie Software unter der MIT-Lizenz, siehe die Datei LICENSE.
"""

import sys

# Mit diesen Versionen ist PYT geprüft. Ältere werden mit einer klaren Meldung abgelehnt.
MINIMUM = (3, 11)


def _too_old() -> None:
    """Meldet verständlich, dass die installierte Python-Version zu alt ist."""
    text = (
        "PYT braucht Python %d.%d oder neuer.\n\nInstalliert ist Python %d.%d."
        % (MINIMUM + tuple(sys.version_info[:2]))
    )
    try:
        import tkinter
        from tkinter import messagebox

        root = tkinter.Tk()
        root.withdraw()
        messagebox.showerror("PYT", text)
        root.destroy()
    except Exception:
        if sys.stderr is not None:
            sys.stderr.write(text + "\n")


if sys.version_info < MINIMUM:
    _too_old()
    sys.exit(2)

from pathlib import Path  # noqa: E402

# Der Programmordner kommt auf den Suchpfad, damit das Paket "pyt" gefunden wird,
# egal von wo aus gestartet wird.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pyt.app import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
