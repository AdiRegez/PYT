"""Zeigt in der Windows-Taskleiste, ob die Zeit läuft: ein grünes Lämpchen auf dem Symbol von PYT.

Windows übernimmt ein geändertes Fenstersymbol nicht immer in die Taskleiste, unter Windows 11 und
bei angehefteten oder über eine Verknüpfung gestarteten Programmen oft nicht. Für einen Zustand sieht
Windows darum ein «Overlay» vor: ein kleines Zusatzbild unten rechts auf der Schaltfläche
(ITaskbarList3::SetOverlayIcon). Dieses Modul spricht die Schnittstelle über ctypes an, ohne
Zusatzpakete. Ausserhalb von Windows tut es nichts.

Jeder Fehler wird abgefangen: Gelingt das Lämpchen nicht, läuft PYT ganz normal weiter.
"""

from __future__ import annotations

import logging
import sys
import uuid
from pathlib import Path

log = logging.getLogger(__name__)

CLSID_TASKBAR_LIST = "56FDF344-FD6D-11D0-958A-006097C9A090"
IID_TASKBAR_LIST3 = "EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF"
# Platz der Methoden in der Methodentabelle von ITaskbarList3:
# IUnknown 0–2 (QueryInterface, AddRef, Release), ITaskbarList 3–7 (HrInit, AddTab, DeleteTab,
# ActivateTab, SetActiveAlt), ITaskbarList2 8 (MarkFullscreenWindow), ITaskbarList3 ab 9
# (SetProgressValue, SetProgressState, RegisterTab, UnregisterTab, SetTabOrder, SetTabActive,
# ThumbBarAddButtons, ThumbBarUpdateButtons, ThumbBarSetImageList, SetOverlayIcon = 18, ...).
RELEASE = 2
HR_INIT = 3
SET_OVERLAY_ICON = 18

CLSCTX_INPROC_SERVER = 0x1
COINIT_APARTMENTTHREADED = 0x2
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x10
SM_CXSMICON = 49


class TaskbarBadge:
    """Das Lämpchen auf der Taskleisten-Schaltfläche eines Fensters."""

    def __init__(self, icon_path: Path | None, description: str, platform: str = sys.platform):
        self.supported = platform == "win32" and icon_path is not None and Path(icon_path).is_file()
        self._icon_path = Path(icon_path) if icon_path else None
        # Der Text, den Vorlesehilfen zum Lämpchen sagen. Er lässt sich ändern (Wechsel der Sprache).
        self.description = description
        self._list = None  # Zeiger auf ITaskbarList3, sobald verbunden
        self._icon = None  # HICON des Lämpchens
        self._ctypes = None

    # ------------------------------------------------------------------

    def show(self, hwnd: int, on: bool) -> bool:
        """Setzt (on=True) oder entfernt (on=False) das Lämpchen.

        Gibt True zurück, wenn Windows es angenommen hat. Kurz nach dem Start gibt es die
        Schaltfläche in der Taskleiste noch nicht; dann gibt es False, und der nächste Versuch klappt.
        """
        if not self.supported or not hwnd:
            return False
        try:
            if not self._connect():
                return False
            icon = self._load_icon() if on else None
            if on and not icon:
                return False
            wintypes = self._ctypes.wintypes
            self._call(SET_OVERLAY_ICON, (wintypes.HWND, wintypes.HICON, wintypes.LPCWSTR),
                       hwnd, icon, self.description if on else None)
            return True
        except Exception as exc:  # auch OSError aus einem HRESULT: nie das Fenster stören
            log.debug("Lämpchen in der Taskleiste nicht gesetzt: %s", exc)
            return False

    def close(self) -> None:
        """Gibt alles frei, was dieses Objekt von Windows bekommen hat."""
        if self._list is not None:
            try:
                ctypes = self._ctypes
                table = ctypes.cast(self._list, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
                ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(table[RELEASE])(self._list)
            except Exception:
                log.debug("Taskleiste: Freigeben fehlgeschlagen", exc_info=True)
            self._list = None
        if self._icon:
            try:
                self._user32().DestroyIcon(self._icon)
            except Exception:
                log.debug("Taskleiste: Symbol freigeben fehlgeschlagen", exc_info=True)
            self._icon = None

    # ------------------------------------------------------------------

    def _connect(self) -> bool:
        if self._list is not None:
            return True
        import ctypes
        import ctypes.wintypes  # noqa: F401  (macht ctypes.wintypes verfügbar)

        self._ctypes = ctypes
        ole32 = ctypes.WinDLL("ole32")
        ole32.CoInitializeEx.argtypes = (ctypes.c_void_p, ctypes.c_ulong)
        ole32.CoInitializeEx.restype = ctypes.c_long  # S_FALSE oder «schon anders eingerichtet» ist in Ordnung
        ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED)
        ole32.CoCreateInstance.argtypes = (
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p),
        )
        ole32.CoCreateInstance.restype = ctypes.HRESULT  # löst bei einem Fehler OSError aus
        clsid = ctypes.create_string_buffer(uuid.UUID(CLSID_TASKBAR_LIST).bytes_le, 16)
        iid = ctypes.create_string_buffer(uuid.UUID(IID_TASKBAR_LIST3).bytes_le, 16)
        pointer = ctypes.c_void_p()
        ole32.CoCreateInstance(clsid, None, CLSCTX_INPROC_SERVER, iid, ctypes.byref(pointer))
        if not pointer.value:
            return False
        self._list = pointer
        try:
            self._call(HR_INIT, ())
        except Exception:
            self.close()
            raise
        return True

    def _call(self, index: int, argtypes: tuple, *args):
        """Ruft die Methode Nummer index des COM-Objekts auf (erstes Argument ist immer das Objekt selbst)."""
        ctypes = self._ctypes
        table = ctypes.cast(self._list, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p)))[0]
        prototype = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *argtypes)
        return prototype(table[index])(self._list, *args)

    def _user32(self):
        ctypes = self._ctypes
        wintypes = ctypes.wintypes
        user32 = ctypes.WinDLL("user32")
        user32.GetSystemMetrics.argtypes = (ctypes.c_int,)
        user32.GetSystemMetrics.restype = ctypes.c_int
        user32.LoadImageW.argtypes = (
            wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT,
        )
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.DestroyIcon.argtypes = (wintypes.HICON,)
        user32.DestroyIcon.restype = wintypes.BOOL
        return user32

    def _load_icon(self):
        if self._icon:
            return self._icon
        user32 = self._user32()
        # Kleine Symbolgrösse dieses Bildschirms (16 bei 100 %, 24 bei 150 %); die Datei hat passende Grössen.
        size = user32.GetSystemMetrics(SM_CXSMICON) or 16
        self._icon = user32.LoadImageW(None, str(self._icon_path), IMAGE_ICON, size, size, LR_LOADFROMFILE)
        return self._icon


def window_handle(root) -> int:
    """Das Fensterhandle, zu dem unter Windows die Schaltfläche in der Taskleiste gehört (Tk: der Rahmen)."""
    try:
        return int(root.wm_frame(), 16)
    except Exception:
        return 0
