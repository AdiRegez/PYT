"""Tests für den Kern der Zeiterfassung."""

from __future__ import annotations

import unittest
from datetime import date, timedelta

from .helpers import TrackerCase, at, needs_central_europe

from pyt.core import PALETTE, TrackerError
from pyt.timeutil import parse_iso, to_iso


class PunchTests(TrackerCase):
    def test_start_and_stop_creates_one_entry(self):
        self.tracker.start()
        status = self.tracker.status()
        self.assertIsNotNone(status["running"])
        self.assertIsNone(status["running"]["project"])

        self.clock.advance(hours=1, minutes=30)
        self.assertEqual(self.tracker.status()["running"]["seconds"], 5400)
        status = self.tracker.stop()

        self.assertIsNone(status["running"])
        entries = self.all_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["start"], at("2026-11-27T08:00:00"))
        self.assertEqual(entries[0]["end"], at("2026-11-27T09:30:00"))
        self.assertEqual(status["today"]["seconds"], 5400)

    def test_stop_without_running_does_nothing(self):
        status = self.tracker.stop()
        self.assertIsNone(status["running"])
        self.assertEqual(self.all_entries(), [])

    def test_toggle_resumes_last_project(self):
        project = self.tracker.create_project({"name": "Unterricht"})
        self.tracker.start(project["id"])
        self.clock.advance(minutes=10)
        self.tracker.toggle()  # aus
        self.clock.advance(minutes=5)
        status = self.tracker.toggle()  # wieder ein
        self.assertEqual(status["running"]["project"], project["id"])

    def test_toggle_falls_back_to_general_when_last_project_archived(self):
        project = self.tracker.create_project({"name": "Alt"})
        self.tracker.start(project["id"])
        self.clock.advance(minutes=10)
        self.tracker.stop()
        self.tracker.update_project(project["id"], {"archived": True})
        status = self.tracker.toggle()
        self.assertIsNone(status["running"]["project"])

    def test_switching_project_is_one_step_without_gap(self):
        a = self.tracker.create_project({"name": "A"})
        b = self.tracker.create_project({"name": "B"})
        self.tracker.start(a["id"])
        self.clock.advance(minutes=20)
        status = self.tracker.start(b["id"])

        self.assertEqual(status["running"]["project"], b["id"])
        entries = self.all_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["project"], a["id"])
        # Der neue Abschnitt beginnt genau dort, wo der alte endet.
        self.assertEqual(entries[0]["end"], status["running"]["start"])

    def test_start_on_running_project_changes_nothing(self):
        self.tracker.start()
        first = self.tracker.status()["running"]["id"]
        self.clock.advance(minutes=3)
        again = self.tracker.start()
        self.assertEqual(again["running"]["id"], first)
        self.assertEqual(self.all_entries(), [])

    def test_very_short_entry_is_discarded(self):
        self.tracker.start()
        self.clock.advance(seconds=3)
        self.tracker.stop()
        self.assertEqual(self.all_entries(), [])

    def test_min_entry_seconds_is_configurable(self):
        config = self.store.load_config()
        config["min_entry_seconds"] = 0
        self.store.save_config(config)
        self.tracker.start()
        self.clock.advance(seconds=3)
        self.tracker.stop()
        self.assertEqual(len(self.all_entries()), 1)

    def test_comment_of_running_entry_is_saved(self):
        self.tracker.start()
        self.tracker.update_running({"comment": "  Elterngespräch vorbereitet  "})
        self.clock.advance(minutes=30)
        self.tracker.stop()
        self.assertEqual(self.all_entries()[0]["comment"], "Elterngespräch vorbereitet")

    def test_running_start_can_be_moved_earlier(self):
        self.tracker.start()
        self.clock.advance(minutes=5)
        status = self.tracker.update_running({"start": "2026-11-27T07:45"})
        self.assertEqual(status["running"]["start"], at("2026-11-27T07:45:00"))
        self.assertEqual(status["running"]["seconds"], 20 * 60)

    def test_moved_start_of_running_entry_counts_as_edited_by_hand(self):
        self.tracker.start()
        self.work(5)
        self.tracker.update_running({"comment": "nur ein Kommentar"})
        today = self.clock.now().date()
        self.assertIsNone(self.tracker.list_entries(today, today)["entries"][0]["edited"])

        self.tracker.update_running({"start": "2026-11-27T07:45"})
        running = self.tracker.list_entries(today, today)["entries"][0]
        self.assertTrue(running["running"])
        self.assertEqual(running["edited"], to_iso(self.clock.now()))

        self.work(10)
        self.tracker.stop()
        self.assertEqual(self.all_entries()[0]["edited"], running["edited"])

    def test_running_start_must_not_overlap_saved_entry(self):
        self.tracker.create_entry({"start": "2026-11-27T06:00", "end": "2026-11-27T07:00"})
        self.tracker.start()
        with self.assertRaises(TrackerError) as raised:
            self.tracker.update_running({"start": "2026-11-27T06:30"})
        self.assertEqual(raised.exception.code, "overlap")

    def test_running_start_must_not_be_in_future(self):
        self.tracker.start()
        with self.assertRaises(TrackerError) as raised:
            self.tracker.update_running({"start": "2026-11-27T09:00"})
        self.assertEqual(raised.exception.code, "in_future")

    def test_update_running_without_running_entry(self):
        with self.assertRaises(TrackerError) as raised:
            self.tracker.update_running({"comment": "x"})
        self.assertEqual(raised.exception.code, "not_running")

    def test_cannot_start_on_archived_or_unknown_project(self):
        project = self.tracker.create_project({"name": "Archiv"})
        self.tracker.update_project(project["id"], {"archived": True})
        with self.assertRaises(TrackerError) as raised:
            self.tracker.start(project["id"])
        self.assertEqual(raised.exception.code, "project_archived")
        with self.assertRaises(TrackerError) as raised:
            self.tracker.start("p_gibtesnicht")
        self.assertEqual(raised.exception.code, "project_not_found")

    def test_rev_changes_on_every_change(self):
        before = self.tracker.status()["rev"]
        self.tracker.start()
        self.assertGreater(self.tracker.status()["rev"], before)


class EntryTests(TrackerCase):
    START = "2026-11-27T12:00:00"

    def test_manual_entry(self):
        entry = self.tracker.create_entry({
            "start": "2026-11-27T08:00",
            "end": "2026-11-27T09:15",
            "comment": "Korrekturen",
        })
        self.assertEqual(entry["source"], "manual")
        listing = self.tracker.list_entries(date(2026, 11, 27), date(2026, 11, 27))
        self.assertEqual(listing["seconds"], 75 * 60)
        self.assertEqual(listing["entries"][0]["comment"], "Korrekturen")

    def test_end_must_be_after_start(self):
        with self.assertRaises(TrackerError) as raised:
            self.tracker.create_entry({"start": "2026-11-27T09:00", "end": "2026-11-27T09:00"})
        self.assertEqual(raised.exception.code, "end_before_start")

    def test_entry_must_not_lie_in_future(self):
        with self.assertRaises(TrackerError) as raised:
            self.tracker.create_entry({"start": "2026-11-27T11:00", "end": "2026-11-27T13:00"})
        self.assertEqual(raised.exception.code, "in_future")

    def test_end_within_current_minute_is_clamped_to_now(self):
        self.clock.set("2026-11-27T12:00:20")
        entry = self.tracker.create_entry({"start": "2026-11-27T11:00", "end": "2026-11-27T12:01"})
        self.assertEqual(entry["end"], at("2026-11-27T12:00:20"))

    def test_entry_longer_than_a_day_is_rejected(self):
        with self.assertRaises(TrackerError) as raised:
            self.tracker.create_entry({"start": "2026-11-25T08:00", "end": "2026-11-26T09:00"})
        self.assertEqual(raised.exception.code, "too_long")

    def test_invalid_time_text(self):
        for bad in ("gestern", "", None, 12, "2026-13-40T99:00", "2026-11-27"):
            with self.assertRaises(TrackerError) as raised:
                self.tracker.create_entry({"start": bad, "end": "2026-11-27T09:00"})
            self.assertEqual(raised.exception.code, "invalid_time")
        with self.assertRaises(TrackerError) as raised:
            self.tracker.create_entry({"start": "2026-11-27T08:00"})
        self.assertEqual(raised.exception.code, "invalid_time")

    def test_overlap_with_saved_entry_is_rejected(self):
        self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        with self.assertRaises(TrackerError) as raised:
            self.tracker.create_entry({"start": "2026-11-27T08:30", "end": "2026-11-27T10:00"})
        self.assertEqual(raised.exception.code, "overlap")
        self.assertEqual(raised.exception.params["start"], at("2026-11-27T08:00:00"))

    def test_adjacent_entries_are_allowed(self):
        self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        self.tracker.create_entry({"start": "2026-11-27T09:00", "end": "2026-11-27T10:00"})
        self.assertEqual(len(self.all_entries()), 2)

    def test_overlap_with_running_entry_is_rejected(self):
        self.clock.set("2026-11-27T10:00:00")
        self.tracker.start()
        self.clock.set("2026-11-27T12:00:00")
        with self.assertRaises(TrackerError) as raised:
            self.tracker.create_entry({"start": "2026-11-27T09:00", "end": "2026-11-27T10:30"})
        self.assertEqual(raised.exception.code, "overlap_running")
        # Direkt davor ist erlaubt.
        self.tracker.create_entry({"start": "2026-11-27T09:00", "end": "2026-11-27T10:00"})

    def test_update_changes_only_given_fields(self):
        project = self.tracker.create_project({"name": "P"})
        entry = self.tracker.create_entry({
            "start": "2026-11-27T08:00",
            "end": "2026-11-27T09:00",
            "comment": "alt",
        })
        updated = self.tracker.update_entry(entry["id"], {"project": project["id"]})
        self.assertEqual(updated["comment"], "alt")
        self.assertEqual(updated["start"], entry["start"])
        self.assertEqual(updated["project"], project["id"])

    def test_only_changed_times_mark_a_stamped_entry_as_edited(self):
        self.tracker.start()
        self.work(60)
        self.tracker.stop()
        entry = self.all_entries()[0]
        self.assertNotIn("edited", entry)

        # Kommentar und Projekt lassen die gestempelten Zeiten unberührt.
        project = self.tracker.create_project({"name": "P"})
        updated = self.tracker.update_entry(entry["id"], {"comment": "Korrekturen", "project": project["id"]})
        self.assertNotIn("edited", updated)
        # Dieselben Zeiten noch einmal zu schicken ändert auch nichts.
        updated = self.tracker.update_entry(entry["id"], {"start": entry["start"], "end": entry["end"]})
        self.assertNotIn("edited", updated)
        self.assertNotIn("edited", self.all_entries()[0])

        earlier_end = to_iso(parse_iso(entry["end"]) - timedelta(minutes=15))
        updated = self.tracker.update_entry(entry["id"], {"end": earlier_end})
        self.assertEqual(updated["end"], earlier_end)
        self.assertEqual(updated["edited"], to_iso(self.clock.now()))
        self.assertEqual(self.all_entries()[0]["edited"], updated["edited"])

    def test_update_times_validates_against_other_entries_but_not_itself(self):
        first = self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        self.tracker.create_entry({"start": "2026-11-27T10:00", "end": "2026-11-27T11:00"})
        # Sich selbst darf ein Abschnitt überschneiden (er wird ja ersetzt).
        self.tracker.update_entry(first["id"], {"end": "2026-11-27T09:30"})
        with self.assertRaises(TrackerError) as raised:
            self.tracker.update_entry(first["id"], {"end": "2026-11-27T10:30"})
        self.assertEqual(raised.exception.code, "overlap")

    def test_moving_entry_to_another_month_moves_it_between_files(self):
        entry = self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        self.assertEqual(self.store.month_keys(), ["2026-11"])
        self.tracker.update_entry(entry["id"], {"start": "2026-10-30T08:00", "end": "2026-10-30T09:00"})
        self.assertEqual(self.store.month_keys(), ["2026-10"])
        self.assertEqual(len(self.all_entries()), 1)

    def test_delete_entry(self):
        entry = self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        self.tracker.delete_entry(entry["id"])
        self.assertEqual(self.all_entries(), [])
        with self.assertRaises(TrackerError) as raised:
            self.tracker.delete_entry(entry["id"])
        self.assertEqual(raised.exception.code, "entry_not_found")

    def test_comment_length_is_limited(self):
        with self.assertRaises(TrackerError) as raised:
            self.tracker.create_entry({
                "start": "2026-11-27T08:00",
                "end": "2026-11-27T09:00",
                "comment": "x" * 2001,
            })
        self.assertEqual(raised.exception.code, "comment_too_long")

    def test_listing_includes_running_entry(self):
        self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        self.tracker.start()
        self.clock.advance(minutes=15)
        listing = self.tracker.list_entries(date(2026, 11, 27), date(2026, 11, 27))
        self.assertEqual(len(listing["entries"]), 2)
        self.assertTrue(listing["entries"][-1]["running"])
        self.assertIsNone(listing["entries"][-1]["end"])
        self.assertEqual(listing["seconds"], 75 * 60)

    def test_range_checks(self):
        with self.assertRaises(TrackerError) as raised:
            self.tracker.list_entries(date(2026, 11, 28), date(2026, 11, 27))
        self.assertEqual(raised.exception.code, "range_invalid")
        with self.assertRaises(TrackerError) as raised:
            self.tracker.report(date(2025, 1, 1), date(2026, 11, 27))
        self.assertEqual(raised.exception.code, "range_too_long")

    def test_unusable_hand_edited_entry_is_skipped_not_fatal(self):
        good = self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00"})
        entries = self.store.load_month("2026-11")
        entries.append({"id": "e_kaputt", "start": "irgendwann", "end": "später"})
        self.store.save_month("2026-11", entries)
        listing = self.tracker.list_entries(date(2026, 11, 27), date(2026, 11, 27))
        self.assertEqual([e["id"] for e in listing["entries"]], [good["id"]])


class MidnightAndClockChangeTests(TrackerCase):
    START = "2026-11-28T10:00:00"

    def test_entry_over_midnight_is_split_between_days(self):
        self.tracker.create_entry({"start": "2026-11-26T22:00", "end": "2026-11-27T01:30"})
        report = self.tracker.report(date(2026, 11, 26), date(2026, 11, 27))
        seconds = {day["date"]: day["seconds"] for day in report["days"]}
        self.assertEqual(seconds["2026-11-26"], 2 * 3600)
        self.assertEqual(seconds["2026-11-27"], 90 * 60)
        self.assertEqual(report["seconds"], 3 * 3600 + 30 * 60)

        only_second_day = self.tracker.list_entries(date(2026, 11, 27), date(2026, 11, 27))
        self.assertEqual(len(only_second_day["entries"]), 1)
        self.assertEqual(only_second_day["entries"][0]["seconds_in_range"], 90 * 60)
        self.assertEqual(only_second_day["entries"][0]["seconds"], 3 * 3600 + 30 * 60)

    def test_entry_ending_exactly_at_midnight_belongs_to_first_day(self):
        self.tracker.create_entry({"start": "2026-11-26T23:00", "end": "2026-11-27T00:00"})
        report = self.tracker.report(date(2026, 11, 26), date(2026, 11, 27))
        seconds = {day["date"]: day["seconds"] for day in report["days"]}
        self.assertEqual(seconds, {"2026-11-26": 3600, "2026-11-27": 0})

    def test_running_entry_over_midnight_counts_only_today_in_status(self):
        self.clock.set("2026-11-27T23:00:00")
        self.tracker.start()
        self.clock.set("2026-11-28T00:20:00")
        status = self.tracker.status()
        self.assertEqual(status["running"]["seconds"], 80 * 60)
        self.assertEqual(status["today"]["date"], "2026-11-28")
        self.assertEqual(status["today"]["seconds"], 20 * 60)

    def test_entry_across_month_boundary_is_found_from_both_sides(self):
        self.clock.set("2026-12-02T10:00:00")
        self.tracker.create_entry({"start": "2026-11-30T23:00", "end": "2026-12-01T01:00"})
        december = self.tracker.list_entries(date(2026, 12, 1), date(2026, 12, 1))
        self.assertEqual(december["seconds"], 3600)
        november = self.tracker.list_entries(date(2026, 11, 30), date(2026, 11, 30))
        self.assertEqual(november["seconds"], 3600)

    @needs_central_europe
    def test_autumn_clock_change_counts_real_elapsed_time(self):
        # In der Nacht auf den 25.10.2026 wird die Uhr von 03:00 auf 02:00 zurückgestellt.
        self.clock.set("2026-10-25T01:30:00")
        self.tracker.start()
        self.clock.advance(hours=3)  # wirklich vergangene Zeit
        self.assertEqual(to_iso(self.clock.now()), "2026-10-25T03:30:00+01:00")
        status = self.tracker.stop()
        self.assertEqual(status["today"]["seconds"], 3 * 3600)
        entry = self.all_entries()[0]
        self.assertEqual(entry["start"], "2026-10-25T01:30:00+02:00")
        self.assertEqual(entry["end"], "2026-10-25T03:30:00+01:00")

    @needs_central_europe
    def test_spring_clock_change_counts_real_elapsed_time(self):
        # In der Nacht auf den 29.03.2026 wird die Uhr von 02:00 auf 03:00 vorgestellt.
        self.clock.set("2026-03-29T01:30:00")
        self.tracker.start()
        self.clock.advance(hours=1)
        self.assertEqual(to_iso(self.clock.now()), "2026-03-29T03:30:00+02:00")
        status = self.tracker.stop()
        self.assertEqual(status["today"]["seconds"], 3600)

    @needs_central_europe
    def test_day_with_clock_change_has_25_hours(self):
        self.clock.set("2026-10-26T12:00:00")
        self.tracker.create_entry({"start": "2026-10-25T00:00", "end": "2026-10-25T12:00"})
        self.tracker.create_entry({"start": "2026-10-25T12:00", "end": "2026-10-26T00:00"})
        report = self.tracker.report(date(2026, 10, 25), date(2026, 10, 25))
        self.assertEqual(report["seconds"], 25 * 3600)


class ProjectTests(TrackerCase):
    def test_create_assigns_palette_colors_in_order(self):
        first = self.tracker.create_project({"name": "Eins"})
        second = self.tracker.create_project({"name": "Zwei"})
        self.assertEqual(first["color"], PALETTE[0])
        self.assertEqual(second["color"], PALETTE[1])

    def test_name_rules(self):
        self.tracker.create_project({"name": "  Projekt   Alpha "})
        self.assertEqual(self.tracker.list_projects()[0]["name"], "Projekt Alpha")
        for bad, code in (("", "name_required"), ("   ", "name_required"), (None, "name_required"),
                          ("x" * 61, "name_too_long"), ("projekt alpha", "name_exists")):
            with self.assertRaises(TrackerError) as raised:
                self.tracker.create_project({"name": bad})
            self.assertEqual(raised.exception.code, code)

    def test_color_must_be_hex(self):
        with self.assertRaises(TrackerError) as raised:
            self.tracker.create_project({"name": "Bunt", "color": "rot"})
        self.assertEqual(raised.exception.code, "color_invalid")
        project = self.tracker.create_project({"name": "Bunt", "color": "#AABBCC"})
        self.assertEqual(project["color"], "#aabbcc")

    def test_rename_keeps_own_name_allowed(self):
        project = self.tracker.create_project({"name": "Alpha"})
        self.tracker.update_project(project["id"], {"name": "alpha"})
        self.assertEqual(self.tracker.list_projects()[0]["name"], "alpha")

    def test_project_with_entries_cannot_be_deleted_only_archived(self):
        project = self.tracker.create_project({"name": "Benutzt"})
        self.tracker.start(project["id"])
        self.clock.advance(minutes=10)
        with self.assertRaises(TrackerError) as raised:
            self.tracker.delete_project(project["id"])
        self.assertEqual(raised.exception.code, "project_running")
        with self.assertRaises(TrackerError) as raised:
            self.tracker.update_project(project["id"], {"archived": True})
        self.assertEqual(raised.exception.code, "project_running")
        self.tracker.stop()
        with self.assertRaises(TrackerError) as raised:
            self.tracker.delete_project(project["id"])
        self.assertEqual(raised.exception.code, "project_in_use")
        self.assertEqual(raised.exception.params["count"], 1)
        self.tracker.update_project(project["id"], {"archived": True})
        self.assertTrue(self.tracker.list_projects()[0]["archived"])

    def test_unused_project_can_be_deleted(self):
        project = self.tracker.create_project({"name": "Leer"})
        self.tracker.delete_project(project["id"])
        self.assertEqual(self.tracker.list_projects(), [])

    def test_usage_numbers(self):
        project = self.tracker.create_project({"name": "Zahlen"})
        self.clock.set("2026-11-27T12:00:00")
        self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00", "project": project["id"]})
        self.tracker.create_entry({"start": "2026-11-27T10:00", "end": "2026-11-27T10:30", "project": project["id"]})
        listed = self.tracker.list_projects(with_usage=True)[0]
        self.assertEqual(listed["count"], 2)
        self.assertEqual(listed["seconds"], 90 * 60)


class ReportTests(TrackerCase):
    START = "2026-11-27T17:00:00"

    def test_totals_per_day_and_project(self):
        a = self.tracker.create_project({"name": "A"})
        self.tracker.create_entry({"start": "2026-11-26T08:00", "end": "2026-11-26T10:00", "project": a["id"]})
        self.tracker.create_entry({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00", "project": a["id"]})
        self.tracker.create_entry({"start": "2026-11-27T13:00", "end": "2026-11-27T13:30"})
        report = self.tracker.report(date(2026, 11, 23), date(2026, 11, 29))

        self.assertEqual(report["seconds"], 3 * 3600 + 30 * 60)
        self.assertEqual(len(report["days"]), 7)
        self.assertEqual(report["count"], 3)
        self.assertEqual(report["projects"][0]["project"], a["id"])
        self.assertEqual(report["projects"][0]["seconds"], 3 * 3600)
        self.assertAlmostEqual(report["projects"][0]["share"], 6 / 7)
        self.assertIsNone(report["projects"][1]["project"])
        self.assertEqual(report["projects"][1]["seconds"], 30 * 60)

    def test_running_entry_is_included(self):
        self.tracker.start()
        self.clock.advance(minutes=45)
        report = self.tracker.report(date(2026, 11, 27), date(2026, 11, 27))
        self.assertEqual(report["seconds"], 45 * 60)

    def test_empty_range(self):
        report = self.tracker.report(date(2026, 11, 1), date(2026, 11, 2))
        self.assertEqual(report["seconds"], 0)
        self.assertEqual(report["projects"], [])


class RecoveryTests(TrackerCase):
    def test_unclean_end_closes_entry_at_last_heartbeat(self):
        self.tracker.start()
        self.work(40)  # letztes Lebenszeichen um 08:40
        self.clock.set("2026-11-28T07:55:00")  # am nächsten Morgen neu gestartet

        tracker = self.reopen()
        notice = tracker.recover_on_start()

        entries = self.all_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["end"], at("2026-11-27T08:40:00"))
        self.assertEqual(notice["type"], "recovered")
        self.assertEqual(notice["entry"], entries[0]["id"])
        self.assertIsNone(tracker.status()["running"])
        self.assertEqual(tracker.status()["notices"], 1)

    def test_nothing_to_recover_after_clean_shutdown(self):
        self.tracker.start()
        self.work(40)
        self.tracker.shutdown()
        tracker = self.reopen()
        self.assertIsNone(tracker.recover_on_start())
        self.assertEqual(len(self.all_entries()), 1)
        self.assertEqual(tracker.status()["notices"], 0)

    def test_recovery_does_not_shorten_an_entry_that_was_already_saved(self):
        # Absturz genau zwischen "Abschnitt gespeichert" und "Zustand geleert".
        self.tracker.start()
        self.work(10)
        self.clock.advance(seconds=15)
        running = dict(self.store.load_state()["running"])
        self.tracker.stop()
        state_after = self.store.load_state()
        state_after["running"] = running
        self.store.save_state(state_after)

        tracker = self.reopen()
        tracker.recover_on_start()
        entries = self.all_entries()
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["end"], at("2026-11-27T08:10:15"))

    def test_dismiss_notice(self):
        self.tracker.start()
        self.work(40)
        tracker = self.reopen()
        notice = tracker.recover_on_start()
        tracker.dismiss_notice(notice["id"])
        self.assertEqual(tracker.list_notices(), [])
        with self.assertRaises(TrackerError):
            tracker.dismiss_notice(notice["id"])


class SleepGapTests(TrackerCase):
    def _sleep_while_running(self):
        """08:00 einstempeln, bis 09:00 arbeiten, dann Ruhezustand bis 10:30."""
        self.tracker.start()
        self.work(60)
        self.clock.set("2026-11-27T10:30:00")
        self.tracker.heartbeat()
        notices = self.tracker.list_notices()
        self.assertEqual(len(notices), 1)
        return notices[0]

    def test_gap_is_noticed(self):
        notice = self._sleep_while_running()
        self.assertEqual(notice["type"], "gap")
        self.assertEqual(notice["from"], at("2026-11-27T09:00:00"))
        self.assertEqual(notice["to"], at("2026-11-27T10:30:00"))

    def test_short_pause_between_heartbeats_is_no_gap(self):
        self.tracker.start()
        self.clock.advance(seconds=20)
        self.tracker.heartbeat()
        self.clock.advance(seconds=120)
        self.tracker.heartbeat()
        self.assertEqual(self.tracker.list_notices(), [])

    def test_no_gap_notice_when_not_running(self):
        self.tracker.heartbeat()
        self.clock.advance(hours=5)
        self.tracker.heartbeat()
        self.assertEqual(self.tracker.list_notices(), [])

    def test_cut_gap_from_running_entry(self):
        notice = self._sleep_while_running()
        self.clock.set("2026-11-27T11:00:00")
        self.tracker.resolve_gap(notice["id"], "cut")

        self.assertEqual(self.spans(), [("08:00", "09:00")])
        status = self.tracker.status()
        self.assertEqual(status["running"]["start"], at("2026-11-27T10:30:00"))
        self.assertEqual(status["today"]["seconds"], 90 * 60)  # 1 h vor und 30 min nach der Lücke
        self.assertEqual(self.tracker.list_notices(), [])
        # Die Schnittzeiten stammen von der Uhr: nichts gilt als von Hand geändert.
        today = self.clock.now().date()
        for entry in self.tracker.list_entries(today, today)["entries"]:
            self.assertIsNone(entry["edited"])

    def test_cut_gap_after_entry_was_stopped(self):
        notice = self._sleep_while_running()
        self.clock.set("2026-11-27T12:00:00")
        self.tracker.stop()
        self.tracker.resolve_gap(notice["id"], "cut")
        self.assertEqual(self.spans(), [("08:00", "09:00"), ("10:30", "12:00")])
        self.assertTrue(all("edited" not in entry for entry in self.all_entries()))

    def test_keep_gap_changes_nothing(self):
        notice = self._sleep_while_running()
        self.clock.set("2026-11-27T11:00:00")
        self.tracker.resolve_gap(notice["id"], "keep")
        self.assertEqual(self.all_entries(), [])
        self.assertEqual(self.tracker.status()["running"]["seconds"], 3 * 3600)
        self.assertEqual(self.tracker.list_notices(), [])

    def test_two_gaps_can_be_cut_in_any_order(self):
        first = self._sleep_while_running()            # Lücke 09:00–10:30
        self.work(30)                                  # arbeiten bis 11:00
        self.clock.set("2026-11-27T13:00:00")          # Lücke 11:00–13:00
        self.tracker.heartbeat()
        second = [n for n in self.tracker.list_notices() if n["id"] != first["id"]][0]
        self.clock.set("2026-11-27T14:00:00")

        self.tracker.resolve_gap(second["id"], "cut")
        self.tracker.resolve_gap(first["id"], "cut")
        self.tracker.stop()
        self.assertEqual(self.spans(), [("08:00", "09:00"), ("10:30", "11:00"), ("13:00", "14:00")])

    def test_manual_entry_inside_gap_is_left_alone(self):
        notice = self._sleep_while_running()
        self.clock.set("2026-11-27T12:00:00")
        self.tracker.stop()
        # Der gespeicherte Abschnitt 08:00–12:00 wird zuerst gekürzt, damit Platz ist.
        entry = self.all_entries()[0]
        self.tracker.update_entry(entry["id"], {"end": "2026-11-27T09:00"})
        inside = self.tracker.create_entry({"start": "2026-11-27T09:30", "end": "2026-11-27T10:00"})
        self.tracker.resolve_gap(notice["id"], "cut")
        ids = {e["id"] for e in self.all_entries()}
        self.assertIn(inside["id"], ids)
        self.assertEqual(len(ids), 2)

    def test_invalid_action(self):
        notice = self._sleep_while_running()
        with self.assertRaises(TrackerError):
            self.tracker.resolve_gap(notice["id"], "loeschen")
        with self.assertRaises(TrackerError):
            self.tracker.resolve_gap("n_gibtesnicht", "cut")


class BackupAndShutdownTests(TrackerCase):
    def test_one_automatic_backup_per_day(self):
        self.tracker.create_project({"name": "Sichern"})
        self.tracker.heartbeat()
        self.clock.advance(hours=2)
        self.tracker.heartbeat()
        backups = sorted(p.name for p in self.store.backup_dir.glob("*.zip"))
        self.assertEqual(backups, ["pyt-sicherung-2026-11-27.zip"])

        self.clock.advance(days=1)
        self.tracker.heartbeat()
        self.assertEqual(len(list(self.store.backup_dir.glob("*.zip"))), 2)

    def test_no_backup_without_data(self):
        self.tracker.heartbeat()
        self.assertFalse(self.store.backup_dir.exists())

    def test_shutdown_stops_running_entry(self):
        self.tracker.start()
        self.clock.advance(minutes=25)
        saved = self.tracker.shutdown()
        self.assertEqual(saved["end"], at("2026-11-27T08:25:00"))
        self.assertIsNone(self.store.load_state()["running"])

    def test_events_are_sent_to_listeners(self):
        events = []
        self.tracker.add_listener(lambda name, data: events.append((name, data.get("source"))))
        self.tracker.toggle(source="hotkey")
        self.clock.advance(minutes=1)
        self.tracker.toggle(source="hotkey")
        self.assertEqual(events, [("started", "hotkey"), ("stopped", "hotkey")])

    def test_broken_listener_does_not_break_punching(self):
        def broken(_name, _data):
            raise RuntimeError("kaputt")
        self.tracker.add_listener(broken)
        with self.assertLogs("pyt.core", level="ERROR"):
            self.tracker.start()
        self.assertIsNotNone(self.tracker.status()["running"])


class TimeTextTests(unittest.TestCase):
    def test_parse_accepts_minutes_seconds_and_offsets(self):
        self.assertEqual(parse_iso("2026-11-27T08:02").second, 0)
        self.assertEqual(to_iso(parse_iso("2026-11-27T08:02:11+01:00")), "2026-11-27T08:02:11+01:00")
        self.assertEqual(parse_iso("2026-11-27T07:02:11Z"), parse_iso("2026-11-27T08:02:11+01:00"))

    def test_parse_rejects_nonsense(self):
        for bad in ("", "heute", "1850-01-01T00:00", "2026-11-27", 5, None):
            with self.assertRaises(ValueError):
                parse_iso(bad)


if __name__ == "__main__":
    unittest.main()


class SearchTests(TrackerCase):
    START = "2026-11-27T18:00:00"

    def setUp(self):
        super().setUp()
        self.math = self.tracker.create_project({"name": "Mathe 3b"})["id"]
        self.german = self.tracker.create_project({"name": "Deutsch 2a"})["id"]
        add = self.tracker.create_entry
        add({"start": "2026-11-25T08:00", "end": "2026-11-25T09:00", "project": self.math, "comment": "Prüfung korrigiert"})
        add({"start": "2026-11-26T08:00", "end": "2026-11-26T09:00", "project": self.german, "comment": "Elterngespräch Familie Keller"})
        add({"start": "2026-11-27T08:00", "end": "2026-11-27T09:00", "project": self.math, "comment": "Prüfung vorbereitet, Strasse zur Schule gesperrt"})
        add({"start": "2026-11-27T10:00", "end": "2026-11-27T11:00", "comment": "Ablage"})

    def comments(self, text, **kwargs) -> list:
        return [entry["comment"] for entry in self.tracker.search(text, **kwargs)["entries"]]

    def test_finds_comments_newest_first(self):
        result = self.tracker.search("prüfung")
        self.assertEqual(result["total"], 2)
        self.assertFalse(result["truncated"])
        self.assertEqual([entry["start"][:10] for entry in result["entries"]], ["2026-11-27", "2026-11-25"])
        self.assertEqual(result["entries"][0]["seconds"], 3600)

    def test_case_umlauts_and_sharp_s_do_not_matter(self):
        self.assertEqual(len(self.comments("PRUFUNG")), 2)
        self.assertEqual(self.comments("straße"), ["Prüfung vorbereitet, Strasse zur Schule gesperrt"])
        self.assertEqual(self.comments("Elterngesprach"), ["Elterngespräch Familie Keller"])

    def test_all_words_must_occur_and_project_names_count(self):
        self.assertEqual(self.comments("prüfung korrigiert"), ["Prüfung korrigiert"])
        self.assertEqual(self.comments("mathe vorbereitet"), ["Prüfung vorbereitet, Strasse zur Schule gesperrt"])
        self.assertEqual(self.comments("deutsch"), ["Elterngespräch Familie Keller"])
        self.assertEqual(self.comments("prüfung keller"), [])

    def test_entries_without_project_are_found_by_the_general_label(self):
        self.assertEqual(self.comments("allgemein"), [])
        self.assertEqual(self.comments("allgemein", general_label="Allgemein"), ["Ablage"])

    def test_running_entry_is_found_too(self):
        self.tracker.start(self.german)
        self.tracker.update_running({"comment": "Aufsätze lesen"})
        self.work(5)
        result = self.tracker.search("aufsatze")
        self.assertEqual([(entry["running"], entry["end"], entry["seconds"]) for entry in result["entries"]], [(True, None, 300)])

    def test_empty_or_oversized_query_is_refused(self):
        for text, code in (("", "search_empty"), ("   ", "search_empty"), ("x" * 201, "invalid_input"), (None, "invalid_input")):
            with self.assertRaises(TrackerError) as raised:
                self.tracker.search(text)
            self.assertEqual(raised.exception.code, code)

    def test_long_result_lists_are_cut_and_say_so(self):
        entries = []
        for number in range(250):
            hour, minute = divmod(number * 5, 60)
            entries.append({
                "id": f"e_{number:04d}", "start": at(f"2026-10-01T{hour:02d}:{minute:02d}:00"),
                "end": at(f"2026-10-01T{hour:02d}:{minute + 4:02d}:00"), "project": None, "comment": f"Serie {number}",
            })
        self.store.save_month("2026-10", entries)
        result = self.tracker.search("serie")
        self.assertEqual((result["total"], len(result["entries"]), result["truncated"]), (250, 200, True))
        self.assertEqual(result["entries"][0]["comment"], "Serie 249")
