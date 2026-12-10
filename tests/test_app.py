import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

import app


class TestCitizenServiceTracker(unittest.TestCase):
    """Test tracker behavior with isolated JSON and CSV storage."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.data_file = Path(self.temp_dir.name) / "requests.json"
        self.csv_file = Path(self.temp_dir.name) / "citizen_requests.csv"
        for attribute, path in (
            ("DATA_FILE", self.data_file), ("CSV_FILE", self.csv_file),
        ):
            patcher = patch.object(app, attribute, path)
            patcher.start()
            self.addCleanup(patcher.stop)

    def create_sample_request(self):
        """Create a synthetic request for lookup and persistence tests."""
        return app.create_request("Test Citizen", "Roads", "Repair a pothole", "LOW")

    def test_create_request(self):
        result = app.create_request(
            "Rahul",
            "Driving Licence",
            "Renewal",
            "HIGH"
        )

        self.assertEqual(result["name"], "Rahul")
        self.assertEqual(result["status"], "OPEN")

    def test_empty_name(self):
        with self.assertRaises(ValueError):
            app.create_request(
                "",
                "Driving Licence",
                "Renewal",
                "HIGH"
            )

    def test_empty_category(self):
        with self.assertRaises(ValueError):
            app.create_request(
                "Rahul",
                "",
                "Renewal",
                "HIGH"
            )

    def test_empty_description(self):
        with self.assertRaises(ValueError):
            app.create_request(
                "Rahul",
                "Driving Licence",
                "",
                "HIGH"
            )

    def test_invalid_priority(self):
        with self.assertRaises(ValueError):
            app.create_request(
                "Rahul",
                "Driving Licence",
                "Renewal",
                "URGENT"
            )

    def test_get_request(self):
        created = app.create_request(
            "Rahul",
            "Driving Licence",
            "Renewal",
            "HIGH"
        )

        result = app.get_request(created["id"])

        self.assertEqual(result["id"], created["id"])

    def test_missing_request(self):
        self.assertIsNone(app.get_request("UNKNOWN"))

    def test_update_status(self):
        created = app.create_request(
            "Rahul",
            "Driving Licence",
            "Renewal",
            "HIGH"
        )

        result = app.update_status(
            created["id"],
            "CLOSED"
        )

        self.assertEqual(result["status"], "CLOSED")
        self.assertEqual(app.get_request(created["id"])["status"], "CLOSED")

    def test_invalid_status(self):
        created = app.create_request(
            "Rahul",
            "Driving Licence",
            "Renewal",
            "HIGH"
        )

        with self.assertRaises(ValueError):
            app.update_status(
                created["id"],
                "INVALID"
            )

    def test_summary(self):
        app.create_request(
            "Rahul",
            "Driving Licence",
            "Renewal",
            "HIGH"
        )

        created = app.create_request(
            "Priya",
            "Birth Certificate",
            "New certificate",
            "LOW"
        )

        app.update_status(created["id"], "CLOSED")

        result = app.get_summary()

        self.assertEqual(result["total"], 2)
        self.assertEqual(result["open"], 1)
        self.assertEqual(result["closed"], 1)

    def test_blank_and_unknown_ids_do_not_change_requests(self):
        self.create_sample_request()
        before = self.data_file.read_bytes()
        for request_id in ("", " \t ", "UNKNOWN", "not-an-id"):
            with self.subTest(request_id=request_id):
                self.assertIsNone(app.get_request(request_id))
                self.assertIsNone(app.update_status(request_id, "CLOSED"))
                self.assertEqual(self.data_file.read_bytes(), before)

    def test_ids_are_case_insensitive_and_trimmed(self):
        request = self.create_sample_request()
        request_id = f"  {request['id'].lower()}  "
        self.assertEqual(app.get_request(request_id), request)
        updated = app.update_status(request_id, "CLOSED")
        self.assertEqual(updated["status"], "CLOSED")
        self.assertEqual(app.get_request(request["id"])["status"], "CLOSED")

    @unittest.expectedFailure
    def test_lookup_rejects_non_string_ids_with_value_error(self):
        """Known gap: populated storage currently causes AttributeError."""
        self.create_sample_request()
        for request_id in (None, 123, True, [], {}):
            with self.assertRaises(ValueError):
                app.get_request(request_id)

    @unittest.expectedFailure
    def test_update_rejects_non_string_ids_with_value_error(self):
        """Known gap: populated storage currently causes AttributeError."""
        self.create_sample_request()
        for request_id in (123, None, False, [], {}):
            with self.assertRaises(ValueError):
                app.update_status(request_id, "CLOSED")

    def test_missing_file_and_empty_list_support_empty_operations(self):
        for existing_file in (False, True):
            with self.subTest(existing_file=existing_file):
                if existing_file:
                    app.save_requests([])
                self.assertEqual(app.load_requests(), [])
                self.assertEqual(app.get_all_requests(), [])
                self.assertIsNone(app.get_request("UNKNOWN"))
                self.assertIsNone(app.update_status("UNKNOWN", "CLOSED"))
                self.assertEqual(
                    app.get_summary(),
                    {"total": 0, "open": 0, "in_progress": 0, "closed": 0},
                )
                output = io.StringIO()
                with redirect_stdout(output):
                    app.show_aging_analysis()
                self.assertIn("No requests to analyze.", output.getvalue())
                self.assertEqual(app.export_requests(), 0)
                with self.csv_file.open(newline="", encoding="utf-8") as file:
                    self.assertEqual(
                        list(csv.reader(file)),
                        [["Request ID", "Name", "Category", "Description",
                          "Status", "Priority"]],
                    )
                self.assertEqual(self.data_file.exists(), existing_file)

    def test_corrupted_json_is_reported_without_overwriting_data(self):
        for content in ("", "{invalid", "["):
            self.data_file.write_text(content, encoding="utf-8")
            for operation in (
                app.load_requests, app.get_all_requests, app.get_summary,
                lambda: app.get_request("UNKNOWN"),
                lambda: app.update_status("UNKNOWN", "CLOSED"),
                self.create_sample_request, app.export_requests,
                app.show_aging_analysis,
            ):
                with self.subTest(content=content, operation=operation):
                    with self.assertRaisesRegex(ValueError, "corrupted"):
                        operation()
                    self.assertEqual(
                        self.data_file.read_text(encoding="utf-8"), content
                    )
            self.assertFalse(self.csv_file.exists())

    def test_non_list_json_roots_are_rejected(self):
        for data in ({}, "requests", 42, True, None):
            with self.subTest(data=data):
                self.data_file.write_text(json.dumps(data), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Invalid request data format"):
                    app.load_requests()

    @unittest.expectedFailure
    def test_load_rejects_non_object_request_entries(self):
        """Known gap: load_requests validates only the outer list."""
        app.save_requests([None])
        with self.assertRaises(ValueError):
            app.load_requests()

    @unittest.expectedFailure
    def test_load_rejects_missing_request_fields(self):
        """Known gap: incomplete stored records are accepted."""
        app.save_requests([{}])
        with self.assertRaises(ValueError):
            app.load_requests()

    @unittest.expectedFailure
    def test_load_rejects_invalid_stored_field_types(self):
        """Known gap: stored field types are not validated."""
        request = self.create_sample_request()
        request["status"] = []
        app.save_requests([request])
        with self.assertRaises(ValueError):
            app.load_requests()

    def test_read_permission_errors_propagate(self):
        self.create_sample_request()
        with patch.object(Path, "open", side_effect=PermissionError("Read denied")):
            with self.assertRaisesRegex(PermissionError, "Read denied"):
                app.load_requests()

    def test_write_permission_errors_preserve_existing_json(self):
        request = self.create_sample_request()
        before = self.data_file.read_bytes()
        original_open = Path.open

        def deny_writes(path, mode="r", *args, **kwargs):
            if "w" in mode:
                raise PermissionError("Write denied")
            return original_open(path, mode, *args, **kwargs)

        for operation in (
            lambda: app.save_requests([]),
            self.create_sample_request,
            lambda: app.update_status(request["id"], "CLOSED"),
            app.export_requests,
        ):
            with self.subTest(operation=operation):
                with patch.object(Path, "open", new=deny_writes):
                    with self.assertRaisesRegex(PermissionError, "Write denied"):
                        operation()
                self.assertEqual(self.data_file.read_bytes(), before)
        self.assertFalse(self.csv_file.exists())

    def test_csv_errors_after_open_are_propagated(self):
        self.create_sample_request()
        with patch.object(app.csv, "writer") as writer_factory:
            writer_factory.return_value.writerow.side_effect = PermissionError(
                "CSV write denied"
            )
            with self.assertRaisesRegex(PermissionError, "CSV write denied"):
                app.export_requests()

    def test_menu_recovers_from_read_and_write_permission_errors(self):
        for choice, operation in (
            ("2", "load_requests"), ("6", "export_requests"),
        ):
            with self.subTest(choice=choice):
                output = io.StringIO()
                with (
                    patch.object(app, operation, side_effect=PermissionError("Denied")),
                    patch("builtins.input", side_effect=[choice, "7"]),
                    redirect_stdout(output),
                ):
                    app.main()
                self.assertIn("Error: Denied", output.getvalue())
                self.assertIn("Goodbye!", output.getvalue())
                self.assertNotIn("Exported", output.getvalue())

    def test_menu_recovers_from_corrupted_json(self):
        self.data_file.write_text("{", encoding="utf-8")
        output = io.StringIO()
        with (
            patch("builtins.input", side_effect=["2", "7"]),
            redirect_stdout(output),
        ):
            app.main()
        self.assertIn("Error: Request data file is corrupted.", output.getvalue())
        self.assertIn("Goodbye!", output.getvalue())

    @unittest.expectedFailure
    def test_creation_does_not_persist_duplicate_generated_ids(self):
        """Known gap: an ID collision is neither retried nor rejected."""
        fixed_uuid = UUID("12345678-1234-5678-1234-567812345678")
        with patch.object(app, "uuid4", return_value=fixed_uuid):
            self.create_sample_request()
            try:
                self.create_sample_request()
            except ValueError:
                pass  # Rejecting a collision is also a valid uniqueness policy.
        requests = app.get_all_requests()
        ids = [request["id"] for request in requests]
        self.assertEqual(len(ids), len(set(ids)))

    def test_existing_duplicate_ids_currently_use_first_match(self):
        """Characterize existing lookup/update behavior, not a uniqueness guarantee."""
        request = self.create_sample_request()
        duplicate = dict(request, name="Second Citizen")
        app.save_requests([request, duplicate])
        self.assertEqual(app.get_request(request["id"]), request)
        updated = app.update_status(request["id"], "CLOSED")
        self.assertEqual(updated["name"], request["name"])
        stored = app.get_all_requests()
        self.assertEqual(stored[0]["status"], "CLOSED")
        self.assertEqual(stored[1], duplicate)

    def test_creation_rejects_non_string_fields_without_writing(self):
        for index in range(4):
            for invalid in (None, 12, True, [], {}):
                with self.subTest(field=index, invalid=invalid):
                    arguments = ["Test Citizen", "Roads", "Repair", "LOW"]
                    arguments[index] = invalid
                    with self.assertRaises(ValueError):
                        app.create_request(*arguments)
                    self.assertFalse(self.data_file.exists())

    def test_whitespace_fields_are_rejected_without_writing(self):
        for index in range(3):
            with self.subTest(field=index):
                arguments = ["Test Citizen", "Roads", "Repair", "LOW"]
                arguments[index] = " \t\n "
                with self.assertRaisesRegex(ValueError, "cannot be blank"):
                    app.create_request(*arguments)
                self.assertFalse(self.data_file.exists())

    def test_update_rejects_non_string_status_without_writing(self):
        request = self.create_sample_request()
        before = self.data_file.read_bytes()
        for status in (None, 12, True, [], {}):
            with self.subTest(status=status):
                with self.assertRaisesRegex(ValueError, "Status must be text"):
                    app.update_status(request["id"], status)
                self.assertEqual(self.data_file.read_bytes(), before)

    def test_age_priority_boundaries(self):
        for days, expected in (
            (0, "LOW"), (1, "LOW"), (3, "LOW"), (4, "MEDIUM"),
            (6, "MEDIUM"), (7, "MEDIUM"), (8, "HIGH"), (365, "HIGH"),
        ):
            with self.subTest(days=days):
                self.assertEqual(app.derive_age_priority(days), expected)

    def test_negative_waiting_days_are_rejected(self):
        for days in (-1, -8):
            with self.subTest(days=days):
                with self.assertRaisesRegex(ValueError, "non-negative"):
                    app.derive_age_priority(days)

    def test_invalid_waiting_day_types_are_rejected(self):
        for days in (None, "4", True, False, 4.0, 3.5, [], {}, float("nan")):
            with self.subTest(days=days):
                with self.assertRaisesRegex(ValueError, "whole number"):
                    app.derive_age_priority(days)

    def test_waiting_days_calendar_boundaries(self):
        for created, current, expected in (
            ("2025-01-10", "2025-01-10", 0),
            ("2025-01-07", "2025-01-10", 3),
            ("2025-01-06", "2025-01-10", 4),
            ("2025-01-03", "2025-01-10", 7),
            ("2025-01-02", "2025-01-10", 8),
            ("2024-12-31", "2025-01-01", 1),
            (date(2024, 2, 28), date(2024, 3, 1), 2),
            (date(2025, 2, 28), "2025-03-01", 1),
        ):
            with self.subTest(created=created, current=current):
                days = app.calculate_waiting_days(created, current)
                self.assertEqual(days, expected)

    def test_invalid_creation_and_current_dates_are_rejected(self):
        for invalid in (
            "", "2025-02-30", "2025-1-01", "20250101",
            "2025-01-01T12:00:00", datetime(2025, 1, 1),
            12, True, [], {},
        ):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    app.calculate_waiting_days(invalid, "2025-01-10")
                with self.assertRaises(ValueError):
                    app.calculate_waiting_days("2025-01-01", invalid)
        with self.assertRaises(ValueError):
            app.calculate_waiting_days(None, "2025-01-10")

    def test_future_creation_date_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "future"):
            app.calculate_waiting_days("2025-01-11", "2025-01-10")

    def test_default_current_date_and_new_request_creation_date(self):
        class FixedDate(date):
            """Keep today's date deterministic."""

            @classmethod
            def today(cls):
                return cls(2025, 1, 10)

        with patch.object(app, "date", FixedDate):
            self.assertEqual(app.calculate_waiting_days("2025-01-02"), 8)
            self.assertEqual(app.calculate_waiting_days("2025-01-02", None), 8)
            request = self.create_sample_request()
        self.assertEqual(request["creation_date"], "2025-01-10")
        self.assertEqual(app.get_all_requests(), [request])

    def test_analysis_reports_unavailable_dates_and_preserves_priorities(self):
        class FixedDate(date):
            """Keep analysis output deterministic."""

            @classmethod
            def today(cls):
                return cls(2025, 1, 10)

        requests = [
            {"id": "OLD", "creation_date": "2025-01-02", "priority": "LOW"},
            {"id": "NEW", "creation_date": "2025-01-10", "priority": "HIGH"},
            {"id": "MEDIUM", "creation_date": "2025-01-06"},
            {"id": "MISSING"},
            {"request_id": "LEGACY"},
            {"id": "INVALID", "creation_date": "bad date"},
            {"id": "NULL", "creation_date": None},
            {"id": "FUTURE", "creation_date": "2025-01-11"},
        ]
        app.save_requests(requests)
        before = self.data_file.read_bytes()
        output = io.StringIO()
        with patch.object(app, "date", FixedDate), redirect_stdout(output):
            app.show_aging_analysis()
        for request_id, days, priority in (
            ("OLD", 8, "HIGH"), ("NEW", 0, "LOW"), ("MEDIUM", 4, "MEDIUM"),
        ):
            self.assertIn(
                f"{request_id}: {days} day(s), age-based priority: {priority}",
                output.getvalue(),
            )
        for request_id in ("MISSING", "LEGACY"):
            self.assertIn(
                f"{request_id}: unavailable (no creation date).", output.getvalue()
            )
        for request_id in ("INVALID", "NULL", "FUTURE"):
            self.assertIn(
                f"{request_id}: unavailable (invalid creation date).",
                output.getvalue(),
            )
        self.assertEqual(self.data_file.read_bytes(), before)
        self.assertEqual(app.get_all_requests(), requests)


if __name__ == "__main__":
    unittest.main()