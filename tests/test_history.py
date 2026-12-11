
import json
import os
import tempfile
import unittest

import history


class TestHistory(unittest.TestCase):

    def setUp(self):
        # Create a temporary directory for test files.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(
            self.temp_dir.name,
            "build_history.json"
        )

    def tearDown(self):
        # Remove the temporary directory after each test.
        self.temp_dir.cleanup()

    def make_entry(self, build, status="SUCCESS"):
        # Create a sample build entry for testing.
        return {
            "timestamp": f"2026-12-11 10:{build:02d}:00",
            "job": "watchman-ci",
            "build": build,
            "status": status,
            "branch": "main",
            "sha": f"abc{build:04d}",
            "author": "Developer",
            "message": f"Build {build}",
            "duration_s": 5.0
        }

    def test_record_build_new_file(self):
        # Verify that a build can be recorded in a new file.
        entry = self.make_entry(1)

        result = history.record_build(entry, self.path)

        self.assertTrue(result)

        with open(self.path, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.assertEqual(data, [entry])

    def test_record_build_append_existing_file(self):
        # Verify that a new build is appended without removing existing records.
        first = self.make_entry(1)
        second = self.make_entry(2)

        history.record_build(first, self.path)
        result = history.record_build(second, self.path)

        self.assertTrue(result)

        with open(self.path, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.assertEqual(data, [first, second])

    def test_record_build_recovers_corrupt_file(self):
        # Verify that recording a build recovers from corrupted JSON.
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("{invalid json")

        entry = self.make_entry(1)

        result = history.record_build(entry, self.path)

        self.assertTrue(result)

        with open(self.path, "r", encoding="utf-8") as file:
            data = json.load(file)

        self.assertEqual(data, [entry])

    def test_record_build_unwritable_path(self):
        # Verify that recording returns False when the destination is invalid.
        invalid_path = os.path.join(
            self.temp_dir.name,
            "missing_folder",
            "history.json"
        )

        result = history.record_build(
            self.make_entry(1),
            invalid_path
        )

        self.assertFalse(result)

    def test_record_build_invalid_entry(self):
        # Verify that recording returns False when the entry cannot be serialized.
        result = history.record_build(object(), self.path)

        self.assertFalse(result)

    def test_load_history_newest_first(self):
        # Verify that build records are returned from newest to oldest.
        entries = [
            self.make_entry(1),
            self.make_entry(2),
            self.make_entry(3)
        ]

        for entry in entries:
            history.record_build(entry, self.path)

        result = history.load_history(path=self.path)

        self.assertEqual(result, list(reversed(entries)))

    def test_load_history_limit_respected(self):
        # Verify that loading history does not exceed the specified limit.
        for number in range(1, 6):
            history.record_build(self.make_entry(number), self.path)

        result = history.load_history(limit=2, path=self.path)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["build"], 5)
        self.assertEqual(result[1]["build"], 4)

    def test_load_history_missing_file(self):
        # Verify that loading history returns an empty list when the file is missing.
        result = history.load_history(path=self.path)

        self.assertEqual(result, [])

    def test_load_history_corrupt_file(self):
        # Verify that loading history returns an empty list for corrupted JSON.
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("{invalid json")

        result = history.load_history(path=self.path)

        self.assertEqual(result, [])

    def test_load_history_zero_limit(self):
        # Verify that a zero limit returns no build records.
        history.record_build(self.make_entry(1), self.path)

        result = history.load_history(limit=0, path=self.path)

        self.assertEqual(result, [])

    def test_stats_mixed_results(self):
        # Verify that statistics correctly count successful and failed builds.
        entries = [
            self.make_entry(1, "SUCCESS"),
            self.make_entry(2, "FAILURE"),
            self.make_entry(3, "SUCCESS"),
            self.make_entry(4, "FAILURE")
        ]

        for entry in entries:
            history.record_build(entry, self.path)

        result = history.stats(self.path)

        self.assertEqual(result, {
            "total": 4,
            "passed": 2,
            "failed": 2,
            "success_rate": 50.0
        })

    def test_stats_no_builds(self):
        # Verify that statistics return zero values when no builds exist.
        result = history.stats(self.path)

        self.assertEqual(result, {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "success_rate": 0.0
        })

    def test_stats_success_rate_rounding(self):
        # Verify that the success rate is rounded to one decimal place.
        entries = [
            self.make_entry(1, "SUCCESS"),
            self.make_entry(2, "SUCCESS"),
            self.make_entry(3, "FAILURE")
        ]

        for entry in entries:
            history.record_build(entry, self.path)

        result = history.stats(self.path)

        self.assertEqual(result["success_rate"], 66.7)

    def test_stats_corrupt_file(self):
        # Verify that statistics return zero values when the history file is corrupted.
        with open(self.path, "w", encoding="utf-8") as file:
            file.write("{invalid json")

        result = history.stats(self.path)

        self.assertEqual(result, {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "success_rate": 0.0
        })


if __name__ == "__main__":
    unittest.main()
