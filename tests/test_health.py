"""Tests für Bewegungspausen und Arbeitsanker (Tagesprogramme)."""

from __future__ import annotations

import json
import zipfile

from .helpers import TrackerCase

from pyt.core import TrackerError
from pyt.health import IDLE_RESET_SECONDS, SNOOZE_MINUTES, HealthService

PROGRAM = {
    "name": "Bürotag",
    "interval_minutes": 30,
    "only_while_working": True,
    "activities": ["Hampelmann", "Hände dehnen", "Wasser holen"],
    "quiet": [],
    "anchors": [],
}


class HealthCase(TrackerCase):
    START = "2026-11-27T08:00:00"

    def setUp(self):
        super().setUp()
        self.events = []
        self.health = self.new_service()

    def new_service(self, example=None) -> HealthService:
        service = HealthService(self.store, self.clock, self.tracker.is_running, example=example)
        service.add_listener(lambda event, payload: self.events.append((event, payload)))
        return service

    def use(self, **changes) -> str:
        """Legt ein Programm an, wählt es für heute und gibt seine Kennung zurück."""
        overview = self.health.create_program(dict(PROGRAM, **changes))
        program_id = overview["programs"][-1]["id"]
        self.health.set_active(program_id)
        return program_id

    def run_for(self, minutes: float = 0, seconds: int = 0, step: int = 15) -> None:
        """Lässt die Uhr laufen und ruft dabei regelmässig den Takt auf, wie im echten Betrieb."""
        remaining = int(minutes * 60) + seconds
        while remaining > 0:
            jump = min(step, remaining)
            self.clock.advance(seconds=jump)
            self.health.tick()
            remaining -= jump

    def pending(self):
        return self.health.status()["pending"]

    def shown(self) -> list:
        return [payload for event, payload in self.events if event == "reminder"]


class ScheduleTests(HealthCase):
    def test_nothing_happens_without_a_program(self):
        self.tracker.start()
        self.run_for(minutes=120)
        self.assertIsNone(self.pending())
        self.assertEqual(self.events, [])

    def test_movement_reminder_comes_after_the_interval_of_work(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=29, seconds=45)
        self.assertIsNone(self.pending())
        self.run_for(seconds=15)
        pending = self.pending()
        self.assertEqual((pending["kind"], pending["text"], pending["test"]), ("move", "Hampelmann", False))
        self.assertEqual(self.shown(), [pending])
        # Solange die Erinnerung offen ist, kommt keine zweite.
        self.run_for(minutes=90)
        self.assertEqual(len(self.shown()), 1)

    def test_only_stamped_time_counts(self):
        self.use()
        self.run_for(minutes=90)  # nicht eingestempelt
        self.assertIsNone(self.pending())
        self.tracker.start()
        self.run_for(minutes=20)
        self.tracker.stop()
        self.run_for(seconds=IDLE_RESET_SECONDS - 30)  # kurz ausgestempelt: zählt nicht als Pause
        self.tracker.start()
        self.run_for(minutes=9, seconds=45)
        self.assertIsNone(self.pending())
        self.run_for(seconds=15)
        self.assertEqual(self.pending()["kind"], "move")

    def test_stamping_out_for_three_minutes_counts_as_a_break(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=25)
        self.tracker.stop()
        self.run_for(seconds=IDLE_RESET_SECONDS)
        self.tracker.start()
        self.run_for(minutes=29)
        self.assertIsNone(self.pending())
        self.run_for(minutes=1)
        self.assertEqual(self.pending()["kind"], "move")

    def test_program_can_count_clock_time_instead_of_work_time(self):
        self.use(only_while_working=False)
        self.run_for(minutes=30)
        self.assertEqual(self.pending()["kind"], "move")

    def test_interval_zero_means_no_movement_reminders(self):
        self.use(interval_minutes=0)
        self.tracker.start()
        self.run_for(minutes=240)
        self.assertIsNone(self.pending())

    def test_computer_sleep_counts_as_a_break(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=25)
        self.clock.advance(minutes=20)  # Ruhezustand: ein einziger grosser Sprung
        self.health.tick()
        self.run_for(minutes=29)
        self.assertIsNone(self.pending())
        self.run_for(minutes=1)
        self.assertEqual(self.pending()["kind"], "move")


class AnswerTests(HealthCase):
    def test_activities_take_turns(self):
        self.use()
        self.tracker.start()
        texts = []
        for _ in range(4):
            self.run_for(minutes=30)
            texts.append(self.pending()["text"])
            self.health.answer(self.pending()["id"], "done")
        self.assertEqual(texts, ["Hampelmann", "Hände dehnen", "Wasser holen", "Hampelmann"])

    def test_turn_of_the_activities_survives_a_restart(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=30)
        program_id = self.pending()["program"]
        self.health.answer(self.pending()["id"], "done")
        self.health = self.new_service()
        self.health.set_active(program_id)
        self.run_for(minutes=30)
        self.assertEqual(self.pending()["text"], "Hände dehnen")

    def test_done_is_counted_and_the_interval_starts_again(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=30)
        first = self.pending()
        overview = self.health.answer(first["id"], "done")
        self.assertIsNone(overview["pending"])
        self.assertEqual(overview["today"], {"move_done": 1, "move_skipped": 0, "anchor_done": 0, "anchor_skipped": 0})
        self.assertIn(("cleared", {"id": first["id"], "action": "done"}), self.events)
        self.run_for(minutes=29)
        self.assertIsNone(self.pending())
        self.run_for(minutes=1)
        self.assertNotEqual(self.pending()["id"], first["id"])

    def test_skip_is_counted_separately(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=30)
        overview = self.health.answer(self.pending()["id"], "skip")
        self.assertEqual((overview["today"]["move_done"], overview["today"]["move_skipped"]), (0, 1))
        self.assertEqual(overview["week"]["move_skipped"], 1)

    def test_later_brings_the_same_reminder_back(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=30)
        first = self.pending()
        self.health.answer(first["id"], "snooze")
        self.assertIsNone(self.pending())
        self.run_for(minutes=SNOOZE_MINUTES, seconds=-15)
        self.assertIsNone(self.pending())
        self.run_for(seconds=15)
        again = self.pending()
        self.assertEqual((again["id"], again["text"]), (first["id"], first["text"]))
        self.assertEqual(self.health.overview()["today"]["move_done"], 0)  # «Später» zählt nicht

    def test_answering_a_reminder_that_is_gone_is_refused(self):
        self.use()
        with self.assertRaises(TrackerError) as raised:
            self.health.answer("r_gibtesnicht", "done")
        self.assertEqual((raised.exception.code, raised.exception.status), ("reminder_gone", 409))
        self.tracker.start()
        self.run_for(minutes=30)
        with self.assertRaises(TrackerError) as raised:
            self.health.answer(self.pending()["id"], "vielleicht")
        self.assertEqual(raised.exception.code, "invalid_input")
        self.assertIsNotNone(self.pending())

    def test_trial_reminder_shows_at_once_and_is_not_counted(self):
        self.use()
        overview = self.health.test_reminder()
        pending = overview["pending"]
        self.assertEqual((pending["kind"], pending["text"], pending["test"]), ("move", "Hampelmann", True))
        self.health.test_reminder()  # ein zweiter Klick ändert nichts
        self.assertEqual(len(self.shown()), 1)
        overview = self.health.answer(pending["id"], "done")
        self.assertEqual(overview["today"]["move_done"], 0)
        # Die Reihenfolge der Aktivitäten rückt durch den Versuch nicht weiter.
        self.tracker.start()
        self.run_for(minutes=30)
        self.assertEqual(self.pending()["text"], "Hampelmann")

    def test_trial_reminder_works_without_a_program(self):
        pending = self.health.test_reminder()["pending"]
        self.assertEqual((pending["kind"], pending["text"], pending["program"]), ("move", "", None))


class QuietAndAnchorTests(HealthCase):
    START = "2026-11-27T11:40:00"

    def test_nothing_happens_in_a_notification_pause_and_it_counts_as_a_break(self):
        self.use(quiet=[{"from": "12:00", "to": "13:00", "label": "Mittag"}])
        self.tracker.start()
        self.run_for(minutes=19)
        self.assertIsNone(self.health.overview()["quiet"])
        self.run_for(minutes=2)
        self.assertEqual(self.health.overview()["quiet"], {"to": "13:00", "label": "Mittag"})
        self.run_for(minutes=59)  # bis 13:00
        self.assertIsNone(self.pending())
        self.run_for(minutes=29)
        self.assertIsNone(self.pending())
        self.run_for(minutes=1)  # 13:30 = 30 Minuten nach der Pause
        self.assertEqual(self.pending()["kind"], "move")

    def test_anchor_comes_at_its_time(self):
        self.use(interval_minutes=0, anchors=[{"time": "12:00", "label": "Mails checken"}])
        self.tracker.start()
        self.run_for(minutes=19, seconds=45)
        self.assertIsNone(self.pending())
        self.run_for(seconds=15)
        pending = self.pending()
        self.assertEqual((pending["kind"], pending["text"]), ("anchor", "Mails checken"))
        overview = self.health.answer(pending["id"], "done")
        self.assertEqual(overview["today"]["anchor_done"], 1)
        self.run_for(minutes=120)
        self.assertIsNone(self.pending())  # ein Anker kommt nur einmal am Tag

    def test_anchor_is_dropped_when_not_working(self):
        self.use(interval_minutes=0, anchors=[{"time": "12:00", "label": "Mails checken"}])
        self.run_for(minutes=30)  # 12:00 geht vorbei, ohne dass gestempelt ist
        self.tracker.start()
        self.run_for(minutes=60)
        self.assertIsNone(self.pending())

    def test_anchor_in_a_notification_pause_is_dropped(self):
        self.use(interval_minutes=0, quiet=[{"from": "11:50", "to": "12:30", "label": ""}],
                 anchors=[{"time": "12:00", "label": "Mails checken"}])
        self.tracker.start()
        self.run_for(minutes=120)
        self.assertIsNone(self.pending())

    def test_anchor_waits_while_another_reminder_is_open(self):
        self.use(interval_minutes=15, anchors=[{"time": "12:00", "label": "Mails checken"}])
        self.tracker.start()
        self.run_for(minutes=15)
        move = self.pending()
        self.assertEqual(move["kind"], "move")
        self.run_for(minutes=10)  # 12:05, der Anker ist fällig, die Bewegungspause noch offen
        self.assertEqual(self.pending()["id"], move["id"])
        self.health.answer(move["id"], "done")
        self.assertEqual(self.pending()["kind"], "anchor")

    def test_plan_lists_anchors_and_pauses_of_today(self):
        self.use(quiet=[{"from": "12:00", "to": "13:00", "label": "Mittag"}],
                 anchors=[{"time": "16:00", "label": "Mails checken"}, {"time": "11:00", "label": "Mails checken"}])
        overview = self.health.overview()
        self.assertEqual([(item["kind"], item["time"], item["past"]) for item in overview["plan"]],
                         [("anchor", "11:00", True), ("quiet", "12:00", False), ("anchor", "16:00", False)])
        self.assertEqual(overview["next_move_seconds"], 30 * 60)
        self.assertTrue(overview["counts_work_time"])
        self.assertFalse(overview["working"])
        self.tracker.start()
        self.run_for(minutes=10)
        self.assertEqual(self.health.overview()["next_move_seconds"], 20 * 60)


class MuteTests(HealthCase):
    def test_silence_holds_reminders_back_until_it_ends(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=30)
        first = self.pending()
        overview = self.health.mute(30)
        self.assertIsNone(overview["pending"])
        self.assertIsNotNone(overview["muted_until"])
        self.assertIn(("cleared", {"id": first["id"], "action": "muted"}), self.events)
        self.run_for(minutes=29, seconds=45)
        self.assertIsNone(self.pending())
        self.run_for(seconds=15)
        self.assertEqual(self.pending()["id"], first["id"])
        self.assertIsNone(self.health.status()["muted_until"])

    def test_silence_can_be_ended_early(self):
        self.use()
        self.tracker.start()
        self.health.mute(120)
        self.run_for(minutes=30)
        self.assertIsNone(self.pending())
        overview = self.health.mute(0)
        self.assertIsNone(overview["muted_until"])
        self.assertEqual(overview["pending"]["kind"], "move")

    def test_reminder_hidden_by_silence_returns_when_silence_is_ended_early(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=30)
        first = self.pending()
        self.health.mute("today")
        self.run_for(minutes=10)
        self.assertIsNone(self.pending())
        overview = self.health.mute(0)
        self.assertEqual(overview["pending"]["id"], first["id"])
        # Auch danach geht es normal weiter: gemacht, und nach 30 Minuten kommt die nächste.
        self.health.answer(first["id"], "done")
        self.run_for(minutes=30)
        self.assertEqual(self.pending()["text"], "Hände dehnen")

    def test_snoozed_reminder_keeps_its_time_through_a_silence(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=30)
        first = self.pending()
        self.health.answer(first["id"], "snooze")
        self.health.mute(30)
        self.health.mute(0)  # Ruhe gleich wieder beendet: «später» gilt weiter
        self.assertIsNone(self.pending())
        self.run_for(minutes=SNOOZE_MINUTES)
        self.assertEqual(self.pending()["id"], first["id"])

    def test_silence_for_today_lasts_until_midnight(self):
        self.use()
        overview = self.health.mute("today")
        self.assertEqual(overview["muted_until"][:16], "2026-11-28T00:00")
        for wrong in (-5, 100000, "morgen", True, None):
            with self.assertRaises(TrackerError):
                self.health.mute(wrong)


class ProgramTests(HealthCase):
    def test_default_program_starts_by_itself(self):
        program_id = self.use()
        self.health.set_default(program_id)
        restarted = self.new_service()
        self.assertIsNone(restarted.status()["active"])  # erst start() setzt das Programm in Gang
        restarted.start()
        self.assertEqual(restarted.status()["active"], program_id)
        self.assertEqual(restarted.overview()["default"], program_id)

    def test_without_default_nothing_runs_after_a_restart(self):
        self.use()
        restarted = self.new_service()
        restarted.start()
        self.assertIsNone(restarted.status()["active"])

    def test_example_program_is_created_once_and_does_not_run_by_itself(self):
        example = dict(PROGRAM, name="Beispiel")
        service = self.new_service(example=example)
        service.start()
        overview = service.overview()
        self.assertEqual([program["name"] for program in overview["programs"]], ["Beispiel"])
        self.assertIsNone(overview["default"])
        self.assertIsNone(overview["active"])
        service.delete_program(overview["programs"][0]["id"])
        again = self.new_service(example=example)
        again.start()
        self.assertEqual(again.overview()["programs"], [])  # wer es löscht, bekommt es nicht wieder

    def test_program_is_stored_in_a_tidy_form(self):
        overview = self.health.create_program({
            "name": "  Home   Office ",
            "interval_minutes": 45,
            "activities": ["  Strecken  ", "", "   "],
            "quiet": [{"from": "15:00", "to": "15:30"}, {"from": "12:00", "to": "13:00", "label": " Mittag "}],
            "anchors": [{"time": "16:00", "label": "Mails"}, {"time": "09:00", "label": " Mails  checken "}],
        })
        program = overview["programs"][0]
        self.assertEqual(program["name"], "Home Office")
        self.assertTrue(program["only_while_working"])
        self.assertEqual(program["activities"], ["Strecken"])
        self.assertEqual([item["from"] for item in program["quiet"]], ["12:00", "15:00"])
        self.assertEqual(program["quiet"][0]["label"], "Mittag")
        self.assertEqual(program["anchors"], [{"time": "09:00", "label": "Mails checken"}, {"time": "16:00", "label": "Mails"}])
        with open(self.store.health_path, encoding="utf-8") as handle:
            self.assertEqual(json.load(handle)["programs"][0]["name"], "Home Office")

    def test_wrong_input_is_refused(self):
        cases = [
            ({"name": "  "}, "name_required"),
            ({"name": "x" * 61}, "name_too_long"),
            ({"interval_minutes": 500}, "number_out_of_range"),
            ({"interval_minutes": "oft"}, "number_out_of_range"),
            ({"only_while_working": "ja"}, "invalid_input"),
            ({"activities": "Hampelmann"}, "invalid_input"),
            ({"activities": ["x" * 121]}, "text_too_long"),
            ({"quiet": [{"from": "13:00", "to": "12:00"}]}, "quiet_invalid"),
            ({"quiet": [{"from": "25:00", "to": "26:00"}]}, "invalid_time"),
            ({"anchors": [{"time": "09:00", "label": " "}]}, "anchor_needs_label"),
            ({"anchors": [{"time": "9 Uhr", "label": "Mails"}]}, "invalid_time"),
        ]
        for changes, code in cases:
            with self.subTest(changes=changes):
                with self.assertRaises(TrackerError) as raised:
                    self.health.create_program(dict(PROGRAM, **changes))
                self.assertEqual(raised.exception.code, code)
        self.assertEqual(self.health.overview()["programs"], [])

    def test_names_are_unique(self):
        first = self.use()
        with self.assertRaises(TrackerError) as raised:
            self.health.create_program(dict(PROGRAM, name="bürotag"))
        self.assertEqual((raised.exception.code, raised.exception.status), ("program_name_exists", 409))
        # Ein Programm darf seinen eigenen Namen behalten.
        overview = self.health.update_program(first, dict(PROGRAM, interval_minutes=20))
        self.assertEqual(overview["programs"][0]["interval_minutes"], 20)

    def test_deleting_the_running_default_program_stops_it(self):
        program_id = self.use()
        self.health.set_default(program_id)
        self.tracker.start()
        self.run_for(minutes=30)
        open_id = self.pending()["id"]
        overview = self.health.delete_program(program_id)
        self.assertEqual((overview["programs"], overview["default"], overview["active"], overview["pending"]),
                         ([], None, None, None))
        self.assertIn(("cleared", {"id": open_id, "action": "cancelled"}), self.events)
        with self.assertRaises(TrackerError) as raised:
            self.health.set_active(program_id)
        self.assertEqual(raised.exception.code, "program_not_found")

    def test_choosing_no_program_stops_reminders_for_today(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=20)
        self.health.set_active(None)
        self.run_for(minutes=60)
        self.assertIsNone(self.pending())

    def test_hand_edited_file_with_nonsense_does_not_break_anything(self):
        program_id = self.use()
        with open(self.store.health_path, encoding="utf-8") as handle:
            data = json.load(handle)
        data["programs"][0]["interval_minutes"] = "sehr oft"
        data["programs"].append("kein Programm")
        data["default"] = 17
        with open(self.store.health_path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        service = HealthService(self.store, self.clock, self.tracker.is_running)
        service.start()
        overview = service.overview()
        self.assertEqual([(p["id"], p["interval_minutes"]) for p in overview["programs"]], [(program_id, 0)])
        self.assertIsNone(overview["default"])

    def test_backup_contains_programs_and_answers(self):
        self.use()
        self.tracker.start()
        self.run_for(minutes=30)
        self.health.answer(self.pending()["id"], "done")
        self.tracker.stop()
        target = self.store.backup(self.clock.now(), manual=True)
        with zipfile.ZipFile(target) as archive:
            names = set(archive.namelist())
        self.assertLessEqual({"health.json", "breaks/2026-11.json", "entries/2026-11.json"}, names)
