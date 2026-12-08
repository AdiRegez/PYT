"""Prüfungen für das Programmfenster, die Einblendung und die Erinnerung (pyt/window.py).

Diese Tests öffnen kurz echte Fenster. Ohne Bildschirm (oder ohne tkinter) werden sie übersprungen.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from .helpers import ROOT

from pyt import look
from pyt.core import Tracker
from pyt.i18n import I18n
from pyt.storage import Store

WEB = ROOT / "web"

try:
    import tkinter

    from pyt import window as window_module

    _probe = tkinter.Tk()
    _probe.destroy()
    DISPLAY_PROBLEM = None
except Exception as error:  # kein tkinter oder keine Anzeige
    DISPLAY_PROBLEM = str(error) or type(error).__name__


class FakeHealth:
    def __init__(self):
        self.answers = []

    def answer(self, item_id: str, action: str) -> None:
        self.answers.append((item_id, action))


class FakeBadge:
    """Lämpchen in der Taskleiste zum Mitschreiben: show() klappt, solange answers nichts anderes sagt."""

    supported = True

    def __init__(self, answers=()):
        self.calls = []
        self.answers = list(answers)
        self.closed = False

    def show(self, hwnd, on):
        self.calls.append(on)
        return self.answers.pop(0) if self.answers else True

    def close(self):
        self.closed = True


@unittest.skipIf(DISPLAY_PROBLEM, f"kein Bildschirm für das Programmfenster: {DISPLAY_PROBLEM}")
class WindowTests(unittest.TestCase):
    def setUp(self):
        self.data_dir = tempfile.mkdtemp(prefix="pyt-test-")
        self.addCleanup(shutil.rmtree, self.data_dir, ignore_errors=True)
        self.tracker = Tracker(Store(self.data_dir))
        self.health = FakeHealth()
        self.opened = []
        patch = mock.patch.dict(os.environ)
        patch.start()
        self.addCleanup(patch.stop)
        os.environ["PYT_THEME"] = "hell"  # unabhängig davon, wie Windows gerade eingestellt ist

    def open(self, **options):
        self.i18n = I18n(WEB / "lang", options.pop("language", "de"))
        window = window_module.StatusWindow(
            self.tracker, self.i18n, "http://127.0.0.1:16252/",
            open_browser=lambda: self.opened.append(True), get_config=dict,
            icon_dir=WEB / "img", health=self.health, **options,
        )
        window.root.withdraw()  # das Programmfenster selbst muss für die Tests nicht sichtbar werden
        self.addCleanup(self.close, window)
        return window

    @staticmethod
    def close(window) -> None:
        try:
            window.root.destroy()
        except tkinter.TclError:
            pass

    def text(self, window, item) -> str:
        return window._hero.itemcget(item, "text")

    def labels(self, key) -> list:
        return [key.canvas.itemcget(item, "text") for item, _left, _top in key._labels]

    # -------------------------------------------------------------- das Fenster

    def test_window_is_drawn_with_its_own_keys(self):
        window = self.open()
        self.assertFalse(window._plain, "das gezeichnete Fenster liess sich nicht aufbauen")
        self.assertEqual(self.text(window, window._digits), "00:00:00")
        self.assertEqual(self.text(window, window._state), "Ausgestempelt.")
        self.assertEqual(self.labels(window._punch), ["Einstempeln", "auf «Allgemein»"])
        self.assertEqual(len(window._focusable), 3)

    @unittest.skipUnless(sys.platform.startswith("linux"), "nur unter Linux fest zugesagt")
    def test_own_fonts_are_available_without_installing_them(self):
        # Unter Windows kann eine Schutzeinstellung fremde Schriften sperren; dann nimmt das Fenster Ersatz.
        # Ob es dort klappt, meldet die Selbstprüfung («eigene Schriften: ja»).
        window = self.open()
        self.assertIn(window_module.DISPLAY_FONT, window._families)
        self.assertIn(window_module.COUNTER_FONT, window._families)
        self.assertEqual(window._f_counter.actual("family"), window_module.COUNTER_FONT)

    def test_window_works_with_substitute_fonts(self):
        with mock.patch.object(window_module, "_load_fonts"), \
                mock.patch.object(window_module, "DISPLAY_FONTS", window_module.TEXT_FONTS), \
                mock.patch.object(window_module, "COUNTER_FONTS", window_module.TEXT_FONTS):
            window = self.open()
        self.assertFalse(window._plain)
        self.assertNotEqual(window._f_counter.actual("family"), window_module.COUNTER_FONT)
        window._punch.command()
        self.assertEqual(self.labels(window._punch), ["Ausstempeln"])

    def test_punch_key_stamps_in_and_latches(self):
        window = self.open()
        window._punch.command()
        self.assertIsNotNone(self.tracker.status()["running"])
        self.assertTrue(window._shown["on"])
        self.assertTrue(window._punch._style["latched"])
        self.assertEqual(self.labels(window._punch), ["Ausstempeln"])
        self.assertRegex(self.text(window, window._state), r"^Läuft auf «Allgemein» seit \d\d:\d\d\.$")
        window._punch.command()
        self.assertIsNone(self.tracker.status()["running"])
        self.assertFalse(window._punch._style["latched"])
        self.assertEqual(self.text(window, window._digits), "00:00:00")

    def test_window_symbol_and_taskbar_lamp_follow_the_clock(self):
        window = self.open()
        window._badge = badge = FakeBadge()
        icons = []
        window._apply_icon = icons.append
        window._update()
        self.assertEqual((icons, badge.calls), ([], []), "ausgestempelt beim Start: nichts zu tun")
        self.tracker.start(None, source="hotkey")  # wie mit dem Pedal
        window._update()
        self.assertEqual((icons, badge.calls), ([True], [True]))
        window._update()
        self.assertEqual((icons, badge.calls), ([True], [True]), "unverändert: kein weiterer Aufruf")
        self.tracker.stop(source="hotkey")
        window._update()
        self.assertEqual((icons, badge.calls), ([True, False], [True, False]))

    def test_lamp_is_tried_again_until_the_taskbar_button_exists(self):
        window = self.open()
        window._badge = badge = FakeBadge(answers=[False, False, True])
        self.tracker.start(None, source="hotkey")
        window._update()
        self.assertFalse(window._badge_on)
        window._update()
        self.assertEqual(badge.calls, [True], "nicht sofort wieder, erst nach einer Pause")
        for _ in range(2):
            window._badge_retry_at = 0.0  # die Pause ist um
            window._update()
        self.assertEqual(badge.calls, [True, True, True])
        self.assertTrue(window._badge_on)

    def test_lamp_is_renewed_now_and_then(self):
        # Startet der Explorer neu, ist das Lämpchen weg; PYT legt es darum regelmässig wieder hin.
        window = self.open()
        window._badge = badge = FakeBadge()
        self.tracker.start(None, source="hotkey")
        window._update()
        window._badge_time -= window_module.BADGE_REFRESH_S
        window._update()
        self.assertEqual(badge.calls, [True, True])

    def test_running_symbol_files_load(self):
        window = self.open()
        window._apply_icon(True)
        window._apply_icon(False)
        if sys.platform != "win32":
            self.assertIsNotNone(window._running_icon)
            self.assertEqual((window._running_icon.width(), window._running_icon.height()), (64, 64))

    def test_closing_the_window_releases_the_lamp(self):
        window = self.open()
        window._badge = badge = FakeBadge()
        window.root.destroy()
        self.assertTrue(badge.closed)

    def test_key_sinks_while_pressed_and_acts_on_release(self):
        window = self.open()
        key = window._punch
        shown = []
        original = window._images.key
        window._images.key = lambda key_look: (shown.append(key_look), original(key_look))[1]
        key._press(None)
        self.assertEqual(shown[-1].sink, key.press)
        self.assertIsNone(self.tracker.status()["running"], "erst das Loslassen stempelt")
        inside = mock.Mock(x=key.x + 10, y=key.y + 10)
        key._release(inside)
        self.assertIsNotNone(self.tracker.status()["running"])
        self.assertEqual(shown[-1].sink, key.press, "eingerastet bleibt die Taste unten")
        key._press(None)
        self.assertEqual(shown[-1].sink, key.depth)
        outside = mock.Mock(x=key.x + 10, y=key.y - 40)
        key._release(outside)
        self.assertIsNotNone(self.tracker.status()["running"], "neben der Taste losgelassen: nichts passiert")

    def test_keyboard_shows_the_focus_ring_and_mouse_hides_it(self):
        window = self.open()
        # Welches Fenster gerade die Eingabe hat, bestimmt das Betriebssystem. Für den Test steht es fest.
        with mock.patch.object(window.root, "focus_get", return_value=window._hero):
            self.assertFalse(window._punch.focused)
            window._by_keyboard(None)
            self.assertTrue(window._punch.focused)
            self.assertEqual([key.focused for _canvas, key in window._focusable], [True, False, False])
            window._by_mouse(None)
            self.assertFalse(window._punch.focused)
        with mock.patch.object(window.root, "focus_get", return_value=window._focusable[2][0]):
            window._by_keyboard(None)
            self.assertEqual([key.focused for _canvas, key in window._focusable], [False, False, True])

    def test_long_project_name_is_shortened_and_window_keeps_its_width(self):
        window = self.open()
        window.root.update_idletasks()
        width = window.root.winfo_reqwidth()
        project = self.tracker.create_project({"name": "Schulentwicklung und Qualitätsmanagement Sekundarstufe I"})
        self.tracker.start(project["id"], "window")
        window._update()
        window.root.update_idletasks()
        self.assertTrue(self.text(window, window._state).endswith("…"))
        self.assertEqual(window.root.winfo_reqwidth(), width)
        self.tracker.stop("window")
        window._update()
        self.assertTrue(self.labels(window._punch)[1].endswith("…"))

    def test_window_scales_with_the_screen(self):
        normal = self.open(scale=1.0)
        large = self.open(scale=2.0)
        self.assertEqual(int(large._hero.cget("width")), 2 * int(normal._hero.cget("width")))
        self.assertEqual(large._punch.depth, 2 * normal._punch.depth)

    def test_dark_theme_can_be_chosen(self):
        os.environ["PYT_THEME"] = "dunkel"
        window = self.open()
        self.assertIs(window.theme, look.DARK)
        self.assertEqual(window.root.cget("bg"), look.DARK.page)
        window._punch.command()  # das gelbe Feld sieht in beiden Darstellungen gleich aus
        self.assertEqual(window._punch._style["background"], look.LIGHT.butter)

    def test_plain_window_is_the_fallback(self):
        window = self.open(plain=True)
        self.assertTrue(window._plain)
        self.assertEqual(window._plain_punch.cget("text"), "Einstempeln")
        window.toggle()
        self.assertEqual(window._plain_punch.cget("text"), "Ausstempeln")
        self.assertIn("Läuft auf «Allgemein»", window._plain_state.cget("text"))

    def test_failed_drawing_falls_back_to_the_plain_window(self):
        with mock.patch.object(window_module.look, "hero_png", side_effect=RuntimeError("kaputt")):
            with self.assertLogs("pyt.window", level="ERROR"):
                window = self.open()
        self.assertTrue(window._plain)
        window.toggle()
        self.assertIsNotNone(self.tracker.status()["running"])

    # -------------------------------------------------------------- Einblendung und Erinnerung

    REMINDER = {"id": "r1", "kind": "move", "text": "Ans Fenster gehen und in die Ferne schauen", "test": True}

    def test_toast_appears_and_goes(self):
        window = self.open()
        window.show_toast("Eingestempelt", "«Allgemein» seit 08:00", True)
        self.assertIsNotNone(window._toast)
        window.root.update()
        self.assertGreater(window._toast.winfo_reqwidth(), 100)
        window._close_toast()
        self.assertIsNone(window._toast)

    def test_reminder_is_answered_with_its_keys(self):
        window = self.open()
        window.show_reminder(self.REMINDER)
        window.root.update()
        shown_id, frame = window._reminder
        self.assertEqual(shown_id, "r1")
        canvas = frame.winfo_children()[0]
        texts = [canvas.itemcget(item, "text") for item in canvas.find_all() if canvas.type(item) == "text"]
        for expected in ("Zeit für eine Bewegungspause", self.REMINDER["text"], "Das ist ein Versuch und zählt nicht mit.",
                         "Gemacht", "In 5 Min. erinnern", "Auslassen"):
            self.assertIn(expected, texts)
        window._answer("r1", "snooze")
        self.assertEqual(self.health.answers, [("r1", "snooze")])
        self.assertIsNone(window._reminder)

    def test_reminder_closes_only_if_it_is_still_the_same(self):
        window = self.open()
        window.show_reminder(self.REMINDER)
        window._close_reminder("etwas-anderes")
        self.assertIsNotNone(window._reminder)
        window._close_reminder("r1")
        self.assertIsNone(window._reminder)

    def test_anchor_reminder_has_its_own_words(self):
        window = self.open()
        window.show_reminder({"id": "a1", "kind": "anchor", "text": "Mails checken"})
        canvas = window._reminder[1].winfo_children()[0]
        texts = [canvas.itemcget(item, "text") for item in canvas.find_all() if canvas.type(item) == "text"]
        self.assertIn("Arbeitsanker", texts)
        self.assertIn("Erledigt", texts)

    def test_reminder_and_toast_fall_back_to_plain_form(self):
        window = self.open()
        with mock.patch.object(window_module.look, "card_png", side_effect=RuntimeError("kaputt")):
            with self.assertLogs("pyt.window", level="ERROR"):
                window.show_reminder(self.REMINDER)
            with self.assertLogs("pyt.window", level="ERROR"):
                window.show_toast("Ausgestempelt", "7 Sek. erfasst", False)
        self.assertIsNotNone(window._reminder)
        self.assertIsNotNone(window._toast)
        window._answer("r1", "done")
        self.assertEqual(self.health.answers, [("r1", "done")])

    def test_a_failing_request_does_not_stop_the_following_ones(self):
        window = self.open()
        window.post("toast", ("nur", "zwei"))  # ein Wert zu wenig
        window.post("reminder", self.REMINDER)
        with self.assertLogs("pyt.window", level="ERROR"):
            self.assertFalse(window._drain_events())
        self.assertIsNotNone(window._reminder)
        window.post("reminder_cleared", "r1")
        window._drain_events()
        self.assertIsNone(window._reminder)

    # -------------------------------------------------------------- Sprache

    def small_keys(self, window) -> list:
        return [self.labels(key)[0] for _canvas, key in window._focusable[1:]]

    def frames(self, window) -> list:
        return [child for child in window.root.winfo_children() if child.winfo_class() == "Frame"]

    def test_window_is_relabelled_in_english_while_the_time_runs(self):
        window = self.open()
        window._badge = FakeBadge()
        window._punch.command()
        self.assertEqual(self.small_keys(window), ["Im Browser öffnen", "Beenden"])
        window.root.update_idletasks()
        width = window.root.winfo_reqwidth()

        self.i18n.set_language("en")
        window.post("language")
        self.assertFalse(window._drain_events())

        self.assertEqual(self.labels(window._punch), ["Punch out"])
        self.assertRegex(self.text(window, window._state), r"^Running on “General” since \d\d:\d\d\.$")
        self.assertEqual(self.text(window, window._today_label), "Today")
        self.assertEqual(self.small_keys(window), ["Open in browser", "Quit"])
        self.assertEqual(len(window._focusable), 3, "die alten Tasten sind abgemeldet")
        self.assertEqual(len(self.frames(window)), 1, "der alte Inhalt ist weg")
        self.assertEqual(window._badge.description, "PYT: punched in, the time is running")
        window.root.update_idletasks()
        self.assertEqual(window.root.winfo_reqwidth(), width, "das Fenster behält seine Breite")
        self.assertIsNotNone(self.tracker.status()["running"], "der Wechsel der Sprache stempelt nicht aus")
        window._punch.command()
        self.assertEqual(self.labels(window._punch), ["Punch in", "on “General”"])

        self.i18n.set_language("de")
        window.relabel()
        self.assertEqual(self.labels(window._punch), ["Einstempeln", "auf «Allgemein»"])
        self.assertEqual(self.small_keys(window), ["Im Browser öffnen", "Beenden"])

    def test_plain_window_is_relabelled_too(self):
        window = self.open(plain=True)
        self.i18n.set_language("en")
        window.relabel()
        self.assertEqual(window._plain_punch.cget("text"), "Punch in")
        self.assertIn("Punched out.", window._plain_state.cget("text"))
        self.assertEqual(len(self.frames(window)), 1)

    def test_failed_relabelling_keeps_the_window_usable(self):
        window = self.open()
        self.i18n.set_language("en")
        with mock.patch.object(window, "_build", side_effect=RuntimeError("kaputt")), \
                self.assertLogs("pyt.window", level="ERROR"):
            window.relabel()
        self.assertEqual(len(self.frames(window)), 1)
        self.assertEqual(len(window._focusable), 3)
        window._punch.command()
        self.assertIsNotNone(self.tracker.status()["running"])

    def test_english_window_and_feedback_words(self):
        window = self.open(language="en")
        self.assertEqual(self.text(window, window._state), "Punched out.")
        self.assertEqual(self.labels(window._punch), ["Punch in", "on “General”"])
        started = window.feedback_text("started", {"project": None, "at": "2026-11-27T08:02:00+01:00"})
        self.assertEqual(started[0], "Punched in")
        self.assertRegex(started[1], r"^“General” since \d\d:\d\d$")
        self.assertEqual(window.feedback_text("started", {"project": None, "switched": True, "at": ""})[0], "Switched")
        self.assertEqual(
            window.feedback_text("stopped", {"saved": True, "seconds": 4380}), ("Punched out", "1 h 13 min recorded", False),
        )

    def test_quit_request_closes_the_window(self):
        window = self.open()
        window.post("quit")
        self.assertTrue(window._drain_events())

    def test_feedback_words(self):
        window = self.open()
        started = window.feedback_text("started", {"project": None, "at": "2026-11-27T08:02:00+01:00"})
        self.assertEqual(started[0], "Eingestempelt")
        self.assertRegex(started[1], r"^«Allgemein» seit \d\d:\d\d$")
        self.assertTrue(started[2])
        self.assertEqual(window.feedback_text("started", {"project": None, "switched": True, "at": ""})[0], "Umgestempelt")
        self.assertEqual(
            window.feedback_text("stopped", {"saved": True, "seconds": 4380}),
            ("Ausgestempelt", "1 Std. 13 Min. erfasst", False),
        )
        self.assertEqual(
            window.feedback_text("stopped", {"saved": False}), ("Ausgestempelt", "zu kurz, nicht erfasst", False),
        )


if __name__ == "__main__":
    unittest.main()
