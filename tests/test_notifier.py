"""Tests for notifier. No mocks needed, it makes no network calls."""

import unittest

import notifier

# a normal commit like the one github_client gives back
COMMIT = {
    "sha": "abc1234",
    "author": "Juan Dela Cruz",
    "message": "Fix login bug",
    "url": "https://github.com/owner/repo/commit/abc1234",
}
BUILD_URL = "http://jenkins.local/job/watchman/42/"


def make_message(status="SUCCESS", commit=COMMIT, duration_s=12.34):
    """Build a message from sample values, changing one at a time."""
    return notifier.format_build_message(
        status, "watchman", 42, "main", commit, duration_s, BUILD_URL)


class FormatBuildMessageTest(unittest.TestCase):

    def test_success_icon(self):
        # success gets the green check only
        text = make_message("SUCCESS")
        self.assertIn("✅", text)
        self.assertNotIn("❌", text)
        self.assertIn("Build SUCCESS", text)

    def test_failure_icon(self):
        # failure gets the red x only
        text = make_message("FAILURE")
        self.assertIn("❌", text)
        self.assertNotIn("✅", text)
        self.assertIn("Build FAILURE", text)

    def test_all_fields_present(self):
        # check every line of the message exactly
        lines = make_message().split("\n")
        self.assertEqual(lines, [
            "**✅ Watchman CI | Build SUCCESS**: watchman #42",
            "Branch: main",
            "Commit: `abc1234` Fix login bug (by Juan Dela Cruz)",
            "Duration: 12.3s",
            "[View build](" + BUILD_URL + ")",
        ])

    def test_commit_not_a_dict_shows_na(self):
        # github call failed and gave back None
        text = make_message(commit=None)
        self.assertIn("Commit: `N/A` N/A (by N/A)", text)

    def test_commit_with_na_values(self):
        # github_client already filled in N/A for us
        na_commit = {"sha": "abc1234", "author": "N/A",
                     "message": "N/A", "url": "N/A"}
        text = make_message(commit=na_commit)
        self.assertIn("Commit: `abc1234` N/A (by N/A)", text)

    def test_missing_commit_keys_show_na(self):
        # only sha is there, the rest should show N/A
        text = make_message(commit={"sha": "abc1234"})
        self.assertIn("Commit: `abc1234` N/A (by N/A)", text)

    def test_bad_duration_shows_na(self):
        # make sure it's "N/A" and not "N/As"
        self.assertIn("Duration: N/A\n", make_message(duration_s="slow"))

    def test_returns_string(self):
        self.assertIsInstance(make_message(), str)


if __name__ == "__main__":
    unittest.main()
