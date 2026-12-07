"""Globale Tastenkürzel (nur Windows).

Das USB-Pedal meldet sich als Tastatur und sendet eine Taste, üblicherweise
F13. PYT meldet diese Taste bei Windows als systemweites Tastenkürzel an und
stempelt bei jedem Druck um, auch wenn ein anderes Programm im Vordergrund ist.

Windows meldet dabei nur die angemeldeten Kürzel. Was sonst getippt wird,
erfährt PYT nicht.

Auf anderen Betriebssystemen ist dieses Modul wirkungslos.
"""

from __future__ import annotations

import logging
import os
import threading
import time

log = logging.getLogger("pyt.hotkey")

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000  # ein gehaltenes Pedal löst nur einmal aus

WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
PM_NOREMOVE = 0x0000
ERROR_HOTKEY_ALREADY_REGISTERED = 1409

# Zwei Auslösungen innerhalb dieser Zeit gelten als ein Druck (Prellen des Tasters).
DEBOUNCE_SECONDS = 0.4

_MODIFIERS = {
    "ctrl": (MOD_CONTROL, "Ctrl"),
    "strg": (MOD_CONTROL, "Ctrl"),
    "control": (MOD_CONTROL, "Ctrl"),
    "alt": (MOD_ALT, "Alt"),
    "shift": (MOD_SHIFT, "Shift"),
    "umschalt": (MOD_SHIFT, "Shift"),
    "win": (MOD_WIN, "Win"),
}
_MODIFIER_ORDER = ["Ctrl", "Alt", "Shift", "Win"]

# Tasten mit Namen: Schreibweise -> (Tastencode, Anzeige, ohne Zusatztaste erlaubt)
_NAMED_KEYS = {
    "space": (0x20, "Space", False),
    "leertaste": (0x20, "Space", False),
    "pause": (0x13, "Pause", True),
    "scrolllock": (0x91, "ScrollLock", True),
    "rollen": (0x91, "ScrollLock", True),
    "insert": (0x2D, "Insert", False),
    "einfg": (0x2D, "Insert", False),
    "home": (0x24, "Home", False),
    "pos1": (0x24, "Home", False),
    "end": (0x23, "End", False),
    "ende": (0x23, "End", False),
    "pageup": (0x21, "PageUp", False),
    "bildauf": (0x21, "PageUp", False),
    "pagedown": (0x22, "PageDown", False),
    "bildab": (0x22, "PageDown", False),
}


class HotkeyError(ValueError):
    """Ein Tastenkürzel ist nicht verständlich oder nicht zulässig.

    code: "hotkey_invalid" oder "hotkey_needs_modifier"
    """

    def __init__(self, code: str, text: str):
        super().__init__(f"{code}: {text}")
        self.code = code
        self.text = text


class Combo:
    """Ein Tastenkürzel: Zusatztasten, Tastencode und einheitliche Schreibweise."""

    def __init__(self, modifiers: int, key_code: int, label: str):
        self.modifiers = modifiers
        self.key_code = key_code
        self.label = label

    def __eq__(self, other):
        return isinstance(other, Combo) and (self.modifiers, self.key_code) == (other.modifiers, other.key_code)

    def __hash__(self):
        return hash((self.modifiers, self.key_code))

    def __repr__(self):
        return f"Combo({self.label})"


def parse_combo(text: str) -> Combo:
    """Liest ein Tastenkürzel wie "F13" oder "Ctrl+Alt+Shift+P".

    Buchstaben, Ziffern und F1–F12 brauchen mindestens Ctrl, Alt oder Win,
    damit das Kürzel das normale Tippen nicht stört. F13–F24 gibt es auf
    üblichen Tastaturen nicht; sie dürfen allein stehen.
    """
    if not isinstance(text, str):
        raise HotkeyError("hotkey_invalid", str(text))
    parts = [part.strip() for part in text.split("+")]
    if not parts or any(not part for part in parts):
        raise HotkeyError("hotkey_invalid", text)

    modifiers = 0
    labels = set()
    key_code = None
    key_label = ""
    allowed_alone = False

    for part in parts:
        lowered = part.lower()
        if lowered in _MODIFIERS:
            value, label = _MODIFIERS[lowered]
            modifiers |= value
            labels.add(label)
            continue
        if key_code is not None:
            raise HotkeyError("hotkey_invalid", text)  # zwei Haupttasten
        if lowered in _NAMED_KEYS:
            key_code, key_label, allowed_alone = _NAMED_KEYS[lowered]
        elif len(lowered) == 1 and "a" <= lowered <= "z":
            key_code, key_label, allowed_alone = ord(lowered.upper()), lowered.upper(), False
        elif len(lowered) == 1 and "0" <= lowered <= "9":
            key_code, key_label, allowed_alone = ord(lowered), lowered, False
        elif lowered.startswith("f") and lowered[1:].isdigit() and 1 <= int(lowered[1:]) <= 24:
            number = int(lowered[1:])
            key_code, key_label, allowed_alone = 0x70 + number - 1, f"F{number}", number >= 13
        else:
            raise HotkeyError("hotkey_invalid", text)

    if key_code is None:
        raise HotkeyError("hotkey_invalid", text)
    if not allowed_alone and not modifiers & (MOD_CONTROL | MOD_ALT | MOD_WIN):
        raise HotkeyError("hotkey_needs_modifier", text)

    ordered = [name for name in _MODIFIER_ORDER if name in labels]
    return Combo(modifiers, key_code, "+".join(ordered + [key_label]))


class _WindowsApi:
    """Die wenigen Windows-Funktionen, die für Tastenkürzel nötig sind."""

    def __init__(self):
        import ctypes
        from ctypes import wintypes

        self._ctypes = ctypes
        self._msg_type = wintypes.MSG
        self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        self._kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

        self._user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
        self._user32.RegisterHotKey.restype = wintypes.BOOL
        self._user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
        self._user32.UnregisterHotKey.restype = wintypes.BOOL
        self._user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
        self._user32.GetMessageW.restype = ctypes.c_int  # kann -1 sein
        self._user32.PeekMessageW.argtypes = [
            ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT,
        ]
        self._user32.PeekMessageW.restype = wintypes.BOOL
        self._user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        self._user32.PostThreadMessageW.restype = wintypes.BOOL
        self._kernel32.GetCurrentThreadId.argtypes = []
        self._kernel32.GetCurrentThreadId.restype = wintypes.DWORD

    def thread_id(self) -> int:
        return self._kernel32.GetCurrentThreadId()

    def prepare_queue(self) -> None:
        """Legt die Nachrichtenwarteschlange dieses Threads an, damit post_quit ankommt."""
        message = self._msg_type()
        self._user32.PeekMessageW(self._ctypes.byref(message), None, 0, 0, PM_NOREMOVE)

    def register(self, hotkey_id: int, modifiers: int, key_code: int):
        """Meldet ein Kürzel an. Gibt (erfolgreich, Fehlernummer) zurück."""
        if self._user32.RegisterHotKey(None, hotkey_id, modifiers, key_code):
            return True, 0
        return False, self._ctypes.get_last_error()

    def unregister(self, hotkey_id: int) -> None:
        self._user32.UnregisterHotKey(None, hotkey_id)

    def get_message(self):
        """Wartet auf die nächste Nachricht. Gibt (Ergebnis, Nachricht, Kennung) zurück."""
        message = self._msg_type()
        result = self._user32.GetMessageW(self._ctypes.byref(message), None, 0, 0)
        return result, message.message, message.wParam

    def post_quit(self, thread_id: int) -> None:
        self._user32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0)


class HotkeyManager:
    """Meldet Tastenkürzel an und ruft bei jedem Druck callback(name) auf."""

    def __init__(self, callback, api_factory=None, supported=None):
        self._callback = callback
        self._api_factory = api_factory or _WindowsApi
        self.supported = (os.name == "nt") if supported is None else supported
        self._lock = threading.Lock()
        self._thread = None
        self._thread_id = None
        self._api = None
        self._status: dict = {}
        self._last_fire: float | None = None   # None: noch kein Druck seit dem Start

    # ------------------------------------------------------------------

    def configure(self, combos: dict) -> dict:
        """Setzt die Kürzel neu. combos: Name -> Text (leer = ausgeschaltet).

        Gibt den Zustand zurück, siehe status().
        """
        with self._lock:
            self._stop_locked()
            status = {}
            wanted = {}
            seen = {}
            for name, text in combos.items():
                text = (text or "").strip()
                if not text:
                    status[name] = {"combo": "", "active": False, "error": None}
                    continue
                try:
                    combo = parse_combo(text)
                except HotkeyError as exc:
                    status[name] = {"combo": text, "active": False, "error": exc.code}
                    continue
                if combo in seen:
                    status[name] = {"combo": combo.label, "active": False, "error": "hotkey_duplicate"}
                    continue
                seen[combo] = name
                wanted[name] = combo
                status[name] = {
                    "combo": combo.label,
                    "active": False,
                    "error": None if self.supported else "hotkey_unsupported",
                }
            self._status = status
            if self.supported and wanted:
                ready = threading.Event()
                self._thread = threading.Thread(
                    target=self._listen, args=(wanted, ready), name="pyt-hotkey", daemon=True
                )
                self._thread.start()
                if not ready.wait(timeout=3):
                    log.error("Tastenkürzel-Thread hat sich nicht gemeldet")
            return self.status()

    def status(self) -> dict:
        return {
            "supported": self.supported,
            "keys": {name: dict(item) for name, item in self._status.items()},
        }

    def stop(self) -> None:
        with self._lock:
            self._stop_locked()

    # ------------------------------------------------------------------

    def _stop_locked(self) -> None:
        thread, self._thread = self._thread, None
        if thread is None:
            return
        if thread.is_alive() and self._api is not None and self._thread_id is not None:
            try:
                self._api.post_quit(self._thread_id)
            except Exception:
                log.exception("Tastenkürzel-Thread konnte nicht benachrichtigt werden")
        thread.join(timeout=2)
        if thread.is_alive():
            log.warning("Tastenkürzel-Thread reagiert nicht; er endet mit dem Programm")
        self._api = None
        self._thread_id = None

    def _listen(self, wanted: dict, ready: threading.Event) -> None:
        registered = {}
        api = None
        try:
            api = self._api_factory()
            self._api = api
            self._thread_id = api.thread_id()
            api.prepare_queue()
            for hotkey_id, (name, combo) in enumerate(wanted.items(), start=1):
                ok, error = api.register(hotkey_id, combo.modifiers | MOD_NOREPEAT, combo.key_code)
                if ok:
                    registered[hotkey_id] = name
                    self._status[name]["active"] = True
                    log.info("Tastenkürzel %s angemeldet", combo.label)
                else:
                    in_use = error == ERROR_HOTKEY_ALREADY_REGISTERED
                    self._status[name]["error"] = "hotkey_in_use" if in_use else "hotkey_failed"
                    log.warning("Tastenkürzel %s nicht angemeldet (Windows-Fehler %s)", combo.label, error)
        except Exception:
            log.exception("Tastenkürzel konnten nicht eingerichtet werden")
            for name in wanted:
                if not self._status[name]["active"]:
                    self._status[name]["error"] = "hotkey_failed"
        finally:
            ready.set()

        if api is None or not registered:
            return
        try:
            while True:
                result, message, identifier = api.get_message()
                if result in (0, -1):
                    break
                if message == WM_HOTKEY and identifier in registered:
                    self._fire(registered[identifier])
        except Exception:
            log.exception("Fehler beim Warten auf Tastenkürzel")
        finally:
            for hotkey_id, name in registered.items():
                try:
                    api.unregister(hotkey_id)
                except Exception:
                    log.exception("Tastenkürzel konnte nicht abgemeldet werden")
                self._status.get(name, {})["active"] = False

    def _fire(self, name: str) -> None:
        now = time.monotonic()
        # Die Uhr zählt ab dem Start des Computers. Darum ist «noch nie gedrückt» kein Zeitpunkt,
        # sonst ginge kurz nach dem Hochfahren der erste Druck verloren.
        if self._last_fire is not None and now - self._last_fire < DEBOUNCE_SECONDS:
            return
        self._last_fire = now
        try:
            self._callback(name)
        except Exception:
            log.exception("Fehler bei der Reaktion auf ein Tastenkürzel")
