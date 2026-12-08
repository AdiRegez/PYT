"""Tests für das Lämpchen in der Windows-Taskleiste (pyt/taskbar.py)."""

from __future__ import annotations

import ctypes
import ctypes.wintypes
import struct
import sys
import types
import unittest
from pathlib import Path

from pyt import taskbar
from pyt.taskbar import SET_OVERLAY_ICON, TaskbarBadge, window_handle

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "web" / "img"
LAMP = IMG / "taskbar-running.ico"


def ico_sizes(path: Path) -> list:
    data = path.read_bytes()
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    assert (reserved, kind) == (0, 1), path
    return sorted((data[6 + 16 * index] or 256) for index in range(count))


class FakeComObject:
    """Ein COM-Objekt zum Ausprobieren: eine Methodentabelle mit 21 Plätzen, die jeden Aufruf aufschreibt."""

    def __init__(self):
        self.calls = []
        prototype = ctypes.CFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_wchar_p)

        def recorder(slot):
            def record(this, hwnd, icon, description):
                self.calls.append((slot, this, hwnd, icon, description))
                return 0
            return prototype(record)

        self._functions = [recorder(slot) for slot in range(21)]
        self.table = (ctypes.c_void_p * 21)(*[ctypes.cast(function, ctypes.c_void_p) for function in self._functions])
        self.object = ctypes.c_void_p(ctypes.addressof(self.table))  # das Objekt: erstes Feld zeigt auf die Tabelle
        self.pointer = ctypes.c_void_p(ctypes.addressof(self.object))


def fake_ctypes():
    """ctypes, wie es unter Windows aussähe: WINFUNCTYPE und HRESULT gibt es sonst nicht."""
    return types.SimpleNamespace(
        WINFUNCTYPE=ctypes.CFUNCTYPE, HRESULT=ctypes.c_long, POINTER=ctypes.POINTER, cast=ctypes.cast,
        c_void_p=ctypes.c_void_p, c_ulong=ctypes.c_ulong, wintypes=ctypes.wintypes,
    )


class BadgeTests(unittest.TestCase):
    def test_does_nothing_outside_windows(self):
        badge = TaskbarBadge(LAMP, "PYT", platform="linux")
        self.assertFalse(badge.supported)
        self.assertFalse(badge.show(1234, True))
        badge.close()

    def test_missing_lamp_file_switches_it_off(self):
        badge = TaskbarBadge(IMG / "gibt-es-nicht.ico", "PYT", platform="win32")
        self.assertFalse(badge.supported)
        self.assertFalse(TaskbarBadge(None, "PYT", platform="win32").supported)

    def test_without_window_nothing_is_called(self):
        badge = TaskbarBadge(LAMP, "PYT", platform="win32")
        badge._connect = lambda: self.fail("ohne Fensterhandle darf nichts aufgerufen werden")
        self.assertFalse(badge.show(0, True))

    def test_on_and_off_call_set_overlay_icon_with_the_right_arguments(self):
        com = FakeComObject()
        badge = TaskbarBadge(LAMP, "PYT: eingestempelt", platform="win32")
        badge._ctypes = fake_ctypes()
        badge._list = com.pointer
        badge._connect = lambda: True
        badge._load_icon = lambda: 5678
        self.assertTrue(badge.show(1234, True))
        self.assertTrue(badge.show(1234, False))
        self.assertEqual([call[0] for call in com.calls], [SET_OVERLAY_ICON, SET_OVERLAY_ICON],
                         "nur Platz 18 der Tabelle (SetOverlayIcon)")
        slot, this, hwnd, icon, description = com.calls[0]
        self.assertEqual(this, ctypes.addressof(com.object), "erstes Argument ist das Objekt selbst")
        self.assertEqual((hwnd, icon, description), (1234, 5678, "PYT: eingestempelt"))
        self.assertEqual(com.calls[1][2:], (1234, None, None), "ausgestempelt: kein Bild, keine Beschreibung")

    def test_errors_never_reach_the_window(self):
        badge = TaskbarBadge(LAMP, "PYT", platform="win32")

        def broken():
            raise OSError(-2147467259, "Unbekannter Fehler")

        badge._connect = broken
        self.assertFalse(badge.show(1234, True))

    def test_slots_follow_the_windows_interface(self):
        # IUnknown 3 + ITaskbarList 5 + ITaskbarList2 1 + neun Methoden von ITaskbarList3 vor SetOverlayIcon.
        self.assertEqual((taskbar.RELEASE, taskbar.HR_INIT, taskbar.SET_OVERLAY_ICON), (2, 3, 3 + 5 + 1 + 9))

    def test_window_handle_of_a_broken_window_is_zero(self):
        class Broken:
            def wm_frame(self):
                raise RuntimeError("kein Fenster")

        self.assertEqual(window_handle(Broken()), 0)


class IconFileTests(unittest.TestCase):
    def test_running_window_icon_has_the_same_sizes_as_the_normal_one(self):
        self.assertEqual(ico_sizes(IMG / "pyt-running.ico"), ico_sizes(IMG / "pyt.ico"))

    def test_lamp_has_the_small_sizes_windows_asks_for(self):
        # 16 bei 100 %, 20 bei 125 %, 24 bei 150 %, 32 bei 200 % Bildschirmskalierung
        self.assertTrue({16, 20, 24, 32} <= set(ico_sizes(LAMP)), ico_sizes(LAMP))


@unittest.skipUnless(sys.platform == "win32", "nur unter Windows")
class RealTaskbarTests(unittest.TestCase):
    """Ruft die echte Schnittstelle von Windows auf. Ob es eine Taskleiste gibt, hängt vom Rechner ab;
    darum zählt hier nur, dass nichts abstürzt und jede Antwort ein Ja oder Nein ist."""

    def test_lamp_can_be_set_and_removed(self):
        import tkinter

        try:
            root = tkinter.Tk()
        except tkinter.TclError as exc:
            self.skipTest(f"kein Fenster möglich: {exc}")
        self.addCleanup(root.destroy)
        root.title("PYT-Test")
        root.update()
        badge = TaskbarBadge(LAMP, "PYT: eingestempelt")
        self.addCleanup(badge.close)
        self.assertTrue(badge.supported)
        handle = window_handle(root)
        self.assertGreater(handle, 0)
        for on in (True, False, True, False):
            self.assertIsInstance(badge.show(handle, on), bool)
            root.update()


if __name__ == "__main__":
    unittest.main()
