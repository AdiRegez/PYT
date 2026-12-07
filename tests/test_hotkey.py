"""Tests für die Tastenkürzel.

Die Windows-Funktionen selbst lassen sich nur unter Windows ausführen. Hier
wird deshalb die Logik drumherum mit einer Attrappe geprüft: Lesen der Kürzel,
Anmelden, Reagieren, Entprellen, Abmelden.
"""

from __future__ import annotations

import queue
from unittest import mock
import unittest

from pyt import hotkey
from pyt.hotkey import (
    MOD_ALT,
    MOD_CONTROL,
    MOD_NOREPEAT,
    MOD_SHIFT,
    WM_HOTKEY,
    WM_QUIT,
    HotkeyError,
    HotkeyManager,
    parse_combo,
)


class ParseTests(unittest.TestCase):
    def test_pedal_key_may_stand_alone(self):
        combo = parse_combo("f13")
        self.assertEqual((combo.modifiers, combo.key_code, combo.label), (0, 0x7C, "F13"))
        self.assertEqual(parse_combo("F24").key_code, 0x87)

    def test_combination_is_normalised(self):
        combo = parse_combo(" shift + strg+ALT + p ")
        self.assertEqual(combo.label, "Ctrl+Alt+Shift+P")
        self.assertEqual(combo.modifiers, MOD_CONTROL | MOD_ALT | MOD_SHIFT)
        self.assertEqual(combo.key_code, ord("P"))

    def test_named_keys(self):
        self.assertEqual(parse_combo("Pause").label, "Pause")
        self.assertEqual(parse_combo("Ctrl+Leertaste").label, "Ctrl+Space")
        self.assertEqual(parse_combo("Alt+7").key_code, ord("7"))

    def test_keys_that_would_disturb_typing_need_a_modifier(self):
        for text in ("P", "7", "F5", "Shift+P", "Shift+F5", "Space"):
            with self.assertRaises(HotkeyError) as raised:
                parse_combo(text)
            self.assertEqual(raised.exception.code, "hotkey_needs_modifier", text)

    def test_nonsense_is_rejected(self):
        for text in ("", "+", "Ctrl+", "Ctrl+Alt", "Ctrl+P+Q", "F25", "F0", "Ctrl+Quatsch", None, 13):
            with self.assertRaises(HotkeyError) as raised:
                parse_combo(text)
            self.assertEqual(raised.exception.code, "hotkey_invalid", text)

    def test_equal_combinations_compare_equal(self):
        self.assertEqual(parse_combo("Ctrl+Alt+P"), parse_combo("alt+strg+p"))
        self.assertNotEqual(parse_combo("Ctrl+Alt+P"), parse_combo("Ctrl+Alt+Q"))


class FakeApi:
    """Verhält sich wie die Windows-Schnittstelle, nur ohne Windows."""

    def __init__(self, failing=None):
        self.messages = queue.Queue()
        self.registered = {}
        self.unregistered = []
        self.failing = failing or {}

    def thread_id(self):
        return 4711

    def prepare_queue(self):
        pass

    def register(self, hotkey_id, modifiers, key_code):
        if key_code in self.failing:
            return False, self.failing[key_code]
        self.registered[hotkey_id] = (modifiers, key_code)
        return True, 0

    def unregister(self, hotkey_id):
        self.unregistered.append(hotkey_id)

    def get_message(self):
        return self.messages.get()

    def post_quit(self, thread_id):
        self.messages.put((0, WM_QUIT, 0))

    def press(self, hotkey_id):
        self.messages.put((1, WM_HOTKEY, hotkey_id))


class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeApi()
        self.pressed = queue.Queue()
        self.manager = HotkeyManager(self.pressed.put, api_factory=lambda: self.api, supported=True)
        self.addCleanup(self.manager.stop)
        self._debounce = hotkey.DEBOUNCE_SECONDS
        self.addCleanup(setattr, hotkey, "DEBOUNCE_SECONDS", self._debounce)

    def test_registered_key_fires_callback_with_its_name(self):
        status = self.manager.configure({"primary": "F13", "secondary": "Ctrl+Alt+Shift+P"})
        self.assertTrue(status["supported"])
        self.assertEqual(status["keys"]["primary"], {"combo": "F13", "active": True, "error": None})
        self.assertTrue(status["keys"]["secondary"]["active"])
        # Das Pedal wird so angemeldet, dass Halten nicht mehrfach auslöst.
        self.assertEqual(self.api.registered[1], (MOD_NOREPEAT, 0x7C))

        hotkey.DEBOUNCE_SECONDS = 0
        self.api.press(1)
        self.assertEqual(self.pressed.get(timeout=2), "primary")
        self.api.press(2)
        self.assertEqual(self.pressed.get(timeout=2), "secondary")

    def test_bouncing_button_counts_once(self):
        self.manager.configure({"primary": "F13"})
        hotkey.DEBOUNCE_SECONDS = 30
        for _ in range(5):
            self.api.press(1)
        self.assertEqual(self.pressed.get(timeout=2), "primary")
        with self.assertRaises(queue.Empty):
            self.pressed.get(timeout=0.3)

    def test_first_press_counts_even_right_after_the_computer_started(self):
        # Die Uhr für die Prellsperre zählt ab dem Start des Computers; kurz danach ist sie noch klein.
        self.manager.configure({"primary": "F13"})
        with mock.patch.object(hotkey.time, "monotonic", return_value=0.1):
            self.api.press(1)
            self.assertEqual(self.pressed.get(timeout=2), "primary")

    def test_key_taken_by_another_program_is_reported(self):
        self.api.failing = {0x7C: hotkey.ERROR_HOTKEY_ALREADY_REGISTERED}
        with self.assertLogs("pyt.hotkey", level="WARNING"):
            status = self.manager.configure({"primary": "F13", "secondary": "Ctrl+Alt+Shift+P"})
        self.assertEqual(status["keys"]["primary"], {"combo": "F13", "active": False, "error": "hotkey_in_use"})
        self.assertTrue(status["keys"]["secondary"]["active"])

    def test_empty_invalid_and_duplicate_entries(self):
        status = self.manager.configure({"primary": "", "secondary": "Quatsch"})
        self.assertEqual(status["keys"]["primary"], {"combo": "", "active": False, "error": None})
        self.assertEqual(status["keys"]["secondary"]["error"], "hotkey_invalid")
        status = self.manager.configure({"primary": "Ctrl+Alt+P", "secondary": "alt+strg+p"})
        self.assertTrue(status["keys"]["primary"]["active"])
        self.assertEqual(status["keys"]["secondary"]["error"], "hotkey_duplicate")

    def test_reconfigure_releases_old_keys_and_stop_ends_thread(self):
        self.manager.configure({"primary": "F13"})
        first_thread = self.manager._thread
        self.manager.configure({"primary": "F14"})
        self.assertFalse(first_thread.is_alive())
        self.assertEqual(self.api.unregistered, [1])
        second_thread = self.manager._thread
        self.manager.stop()
        self.assertFalse(second_thread.is_alive())
        self.assertFalse(self.manager.status()["keys"]["primary"]["active"])

    def test_error_in_callback_does_not_stop_listening(self):
        calls = []

        def failing(name):
            calls.append(name)
            if len(calls) == 1:
                raise RuntimeError("kaputt")
            self.pressed.put(name)

        manager = HotkeyManager(failing, api_factory=lambda: self.api, supported=True)
        self.addCleanup(manager.stop)
        manager.configure({"primary": "F13"})
        hotkey.DEBOUNCE_SECONDS = 0
        with self.assertLogs("pyt.hotkey", level="ERROR"):
            self.api.press(1)
            self.api.press(1)
            self.assertEqual(self.pressed.get(timeout=2), "primary")

    def test_unsupported_system_starts_nothing(self):
        manager = HotkeyManager(self.pressed.put, api_factory=lambda: self.api, supported=False)
        status = manager.configure({"primary": "F13"})
        self.assertFalse(status["supported"])
        self.assertEqual(status["keys"]["primary"], {"combo": "F13", "active": False, "error": "hotkey_unsupported"})
        self.assertIsNone(manager._thread)

    def test_broken_windows_interface_is_reported_not_fatal(self):
        def broken():
            raise OSError("user32 fehlt")

        manager = HotkeyManager(self.pressed.put, api_factory=broken, supported=True)
        self.addCleanup(manager.stop)
        with self.assertLogs("pyt.hotkey", level="ERROR"):
            status = manager.configure({"primary": "F13"})
        self.assertEqual(status["keys"]["primary"]["error"], "hotkey_failed")


if __name__ == "__main__":
    unittest.main()
