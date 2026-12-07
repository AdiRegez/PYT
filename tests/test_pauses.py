"""Prüfungen für Pausenarten, Arbeitgeber und Tagessoll."""

from __future__ import annotations

from datetime import date

from .helpers import TrackerCase

from pyt.core import TrackerError

DAY = date(2026, 11, 27)


class PauseTests(TrackerCase):
    def pauses(self) -> list:
        return [(p["start"][11:16], p["end"][11:16], p["kind"]) for p in self.store.load_pauses("2026-11")]

    def test_break_symbol_stamps_out_and_the_pause_is_recorded_on_return(self):
        self.tracker.start()
        self.work(60)
        status = self.tracker.stop("ui", "coffee")
        self.assertIsNone(status["running"])
        self.assertEqual(status["pause"]["kind"], "coffee")
        self.assertEqual(self.pauses(), [], "festgehalten wird erst beim Einstempeln")
        self.clock.advance(minutes=12)
        self.assertEqual(self.tracker.status()["pause"]["seconds"], 720)
        status = self.tracker.start()
        self.assertIsNone(status["pause"])
        self.assertEqual(self.pauses(), [("09:00", "09:12", "coffee")])
        self.assertEqual(status["today"]["pause_seconds"], 720)

    def test_plain_stamping_out_counts_as_other_pause(self):
        self.tracker.toggle("hotkey")
        self.work(30)
        self.tracker.toggle("hotkey")
        self.clock.advance(minutes=5)
        self.tracker.toggle("hotkey")
        self.assertEqual(self.pauses(), [("08:30", "08:35", "other")])

    def test_kind_can_be_chosen_while_the_pause_runs(self):
        self.tracker.start()
        self.work(10)
        self.tracker.stop()
        self.clock.advance(minutes=3)
        self.assertEqual(self.tracker.set_pause_kind("phone")["pause"]["kind"], "phone")
        self.clock.advance(minutes=3)
        self.tracker.start()
        self.assertEqual(self.pauses(), [("08:10", "08:16", "phone")])

    def test_kind_needs_a_running_pause_and_a_known_name(self):
        with self.assertRaises(TrackerError) as caught:
            self.tracker.set_pause_kind("coffee")
        self.assertEqual(caught.exception.code, "no_pause")
        self.tracker.start()
        with self.assertRaises(TrackerError) as caught:
            self.tracker.stop("ui", "siesta")
        self.assertEqual(caught.exception.code, "pause_kind_invalid")
        self.assertTrue(self.tracker.is_running(), "ein falscher Name stempelt nicht aus")

    def test_very_short_gap_is_no_pause(self):
        self.tracker.start()
        self.work(10)
        self.tracker.stop("ui", "toilet")
        self.clock.advance(seconds=40)
        self.tracker.start()
        self.assertEqual(self.pauses(), [])

    def test_overnight_is_not_a_pause(self):
        self.tracker.start()
        self.work(10)
        self.tracker.stop("ui", "meal")
        self.clock.set("2026-11-28T07:30:00")
        self.assertIsNone(self.tracker.status()["pause"])
        self.tracker.start()
        self.assertEqual(self.pauses(), [])

    def test_switching_projects_is_no_pause(self):
        project = self.tracker.create_project({"name": "Mathe"})
        self.tracker.start()
        self.work(10)
        self.tracker.start(project["id"])
        self.assertEqual(self.pauses(), [])
        self.assertIsNone(self.tracker.status()["pause"])

    def test_pause_can_be_changed_and_deleted(self):
        self.tracker.start()
        self.work(10)
        self.tracker.stop()
        self.clock.advance(minutes=5)
        self.tracker.start()
        pause_id = self.store.load_pauses("2026-11")[0]["id"]
        self.assertEqual(self.tracker.update_pause(pause_id, {"kind": "smoke"})["kind"], "smoke")
        with self.assertRaises(TrackerError):
            self.tracker.update_pause(pause_id, {"kind": "nix"})
        self.tracker.delete_pause(pause_id)
        self.assertEqual(self.pauses(), [])
        with self.assertRaises(TrackerError) as caught:
            self.tracker.delete_pause(pause_id)
        self.assertEqual(caught.exception.status, 404)

    def test_report_sums_pauses_by_kind_and_day(self):
        self.tracker.start()
        self.work(60)
        self.tracker.stop("ui", "coffee")
        self.clock.advance(minutes=10)
        self.tracker.start()
        self.work(60)
        self.tracker.stop("ui", "meal")
        self.clock.advance(minutes=45)
        self.tracker.start()
        self.work(30)
        self.tracker.stop("ui", "coffee")
        self.clock.advance(minutes=5)
        self.tracker.start()
        report = self.tracker.report(DAY, DAY)
        self.assertEqual(report["pauses"]["seconds"], 3600)
        self.assertEqual(report["pauses"]["count"], 3)
        kinds = {item["kind"]: (item["seconds"], item["count"]) for item in report["pauses"]["kinds"]}
        self.assertEqual(kinds, {"coffee": (900, 2), "meal": (2700, 1)})
        self.assertEqual(report["days"][0]["pause_seconds"], 3600)
        self.assertEqual([item["kind"] for item in report["pauses"]["items"]], ["coffee", "meal", "coffee"])

    def test_report_counts_answered_movement_breaks(self):
        self.store.save_breaks("2026-11", [
            {"id": "b1", "at": "2026-11-27T09:00:00+01:00", "kind": "move", "action": "done"},
            {"id": "b2", "at": "2026-11-27T10:00:00+01:00", "kind": "move", "action": "skipped"},
            {"id": "b3", "at": "2026-11-27T11:00:00+01:00", "kind": "anchor", "action": "done"},
            {"id": "b4", "at": "2026-11-20T11:00:00+01:00", "kind": "move", "action": "done"},
        ])
        report = self.tracker.report(DAY, DAY)
        self.assertEqual(report["moves"], {"move_done": 1, "move_skipped": 1, "anchor_done": 1, "anchor_skipped": 0})
        self.assertEqual((report["days"][0]["moves_done"], report["days"][0]["moves_skipped"]), (1, 1))


class EmployerTests(TrackerCase):
    def setUp(self):
        super().setUp()
        self.school = self.tracker.create_employer({"name": "Schule Muster", "target_minutes": 120})
        self.office = self.tracker.create_employer({"name": "Büro", "target_minutes": 0})
        self.math = self.tracker.create_project({"name": "Mathe", "employer": self.school["id"]})
        self.events = []
        self.tracker.add_listener(lambda event, payload: self.events.append((event, payload)))

    def test_employers_are_listed_with_their_projects(self):
        self.tracker.create_project({"name": "Deutsch", "employer": self.school["id"]})
        self.tracker.set_general_employer(self.office["id"])
        listed = self.tracker.list_employers()
        self.assertEqual(listed["general"], self.office["id"])
        self.assertEqual(
            [(e["name"], e["target_minutes"], e["projects"]) for e in listed["employers"]],
            [("Schule Muster", 120, 2), ("Büro", 0, 1)],
        )
        self.assertEqual(self.tracker.list_projects()[0]["employer"], self.school["id"])

    def test_input_is_checked(self):
        for payload, code in (
            ({"name": "  "}, "name_required"),
            ({"name": "schule muster"}, "employer_exists"),
            ({"name": "Neu", "target_minutes": 1441}, "number_out_of_range"),
            ({"name": "Neu", "target_minutes": "8"}, "number_out_of_range"),
        ):
            with self.assertRaises(TrackerError) as caught:
                self.tracker.create_employer(payload)
            self.assertEqual(caught.exception.code, code)
        with self.assertRaises(TrackerError) as caught:
            self.tracker.create_project({"name": "X", "employer": "a_gibtsnicht"})
        self.assertEqual(caught.exception.code, "employer_not_found")
        self.assertEqual(self.tracker.update_employer(self.school["id"], {"target_minutes": 90})["name"], "Schule Muster")
        self.assertEqual(self.tracker.update_employer(self.school["id"], {"name": "Schule Muster"})["target_minutes"], 90)

    def test_deleting_an_employer_keeps_its_projects(self):
        self.tracker.set_general_employer(self.school["id"])
        self.tracker.delete_employer(self.school["id"])
        self.assertIsNone(self.tracker.list_projects()[0]["employer"])
        self.assertIsNone(self.tracker.list_employers()["general"])
        with self.assertRaises(TrackerError):
            self.tracker.delete_employer(self.school["id"])

    def test_today_shows_progress_towards_the_target(self):
        self.tracker.start(self.math["id"])
        self.work(90)
        today = self.tracker.status()["today"]["employers"]
        self.assertEqual(
            [(e["name"], e["seconds"], e["target_seconds"], e["reached"]) for e in today],
            [("Schule Muster", 5400, 7200, False), ("Büro", 0, 0, False)],
        )

    def test_reaching_the_target_is_announced_once(self):
        self.tracker.start(self.math["id"])
        self.work(119)
        self.assertEqual([n for n in self.tracker.list_notices() if n["type"] == "target"], [])
        self.work(2)
        notices = [n for n in self.tracker.list_notices() if n["type"] == "target"]
        self.assertEqual([(n["name"], n["target_seconds"], n["date"]) for n in notices], [("Schule Muster", 7200, "2026-11-27")])
        self.assertEqual([event for event, _payload in self.events if event == "target_reached"], ["target_reached"])
        self.work(30)
        self.tracker.stop()
        self.assertEqual(len([n for n in self.tracker.list_notices() if n["type"] == "target"]), 1)
        self.tracker.dismiss_notice(notices[0]["id"])
        self.clock.advance(minutes=5)
        self.tracker.start(self.math["id"])
        self.work(5)
        self.assertEqual([n for n in self.tracker.list_notices() if n["type"] == "target"], [], "nicht noch einmal am selben Tag")

    def test_target_counts_all_projects_of_the_employer_and_general_time(self):
        other = self.tracker.create_project({"name": "Deutsch", "employer": self.school["id"]})
        self.tracker.set_general_employer(self.school["id"])
        self.tracker.start(self.math["id"])
        self.work(50)
        self.tracker.start(other["id"])
        self.work(40)
        self.tracker.start(None)
        self.work(29)
        self.assertFalse(self.tracker.status()["today"]["employers"][0]["reached"])
        self.work(1)
        self.tracker.stop()
        self.assertTrue(self.tracker.status()["today"]["employers"][0]["reached"])
        self.assertEqual(len([n for n in self.tracker.list_notices() if n["type"] == "target"]), 1)

    def test_next_day_announces_again_and_drops_the_old_notice(self):
        self.tracker.start(self.math["id"])
        self.work(121)
        self.tracker.stop()
        self.clock.set("2026-11-28T08:00:00")
        self.tracker.start(self.math["id"])
        self.work(121)
        notices = [n for n in self.tracker.list_notices() if n["type"] == "target"]
        self.assertEqual([n["date"] for n in notices], ["2026-11-28"])

    def test_report_groups_by_employer(self):
        free = self.tracker.create_project({"name": "Frei"})
        self.tracker.start(self.math["id"])
        self.work(130)
        self.tracker.start(free["id"])
        self.work(30)
        self.tracker.stop()
        report = self.tracker.report(date(2026, 11, 26), DAY)
        rows = {row["employer"]: row for row in report["employers"]}
        self.assertEqual(rows[self.school["id"]]["seconds"], 7800)
        self.assertEqual((rows[self.school["id"]]["days_worked"], rows[self.school["id"]]["days_met"]), (1, 1))
        self.assertEqual(rows[None]["seconds"], 1800)
        self.assertEqual(rows[self.office["id"]]["seconds"], 0)
        self.assertEqual({p["project"]: p["employer"] for p in report["projects"]},
                         {self.math["id"]: self.school["id"], free["id"]: None})
        day = report["days"][1]
        self.assertEqual({item["employer"]: item["seconds"] for item in day["employers"]},
                         {self.school["id"]: 7800, None: 1800})

    def test_export_names_the_employer(self):
        self.tracker.start(self.math["id"])
        self.work(10)
        self.tracker.stop()
        self.assertEqual(self.tracker.export_rows(DAY, DAY)[0]["employer"], "Schule Muster")
