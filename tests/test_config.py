"""Tests for config.get_setting."""

import os
import unittest
from unittest import mock

import config


class GetSettingTests(unittest.TestCase):

    @mock.patch.dict(os.environ, {"WEBEX_TOKEN": "abc123"}, clear=True)
    def test_present_value_is_returned(self):
        self.assertEqual(config.get_setting("WEBEX_TOKEN"), "abc123")

    @mock.patch.dict(os.environ, {"WEBEX_TOKEN": "abc123"}, clear=True)
    def test_present_value_wins_over_default(self):
        self.assertEqual(config.get_setting("WEBEX_TOKEN", "other"), "abc123")

    @mock.patch.dict(os.environ, {}, clear=True)
    def test_missing_returns_none(self):
        self.assertIsNone(config.get_setting("WEBEX_TOKEN"))

    @mock.patch.dict(os.environ, {}, clear=True)
    def test_missing_returns_default(self):
        self.assertEqual(config.get_setting("WEBEX_TOKEN", "fallback"),
                         "fallback")

    @mock.patch.dict(os.environ, {"WEBEX_TOKEN": ""}, clear=True)
    def test_empty_string_returns_default(self):
        self.assertEqual(config.get_setting("WEBEX_TOKEN", "fallback"),
                         "fallback")

    @mock.patch.dict(os.environ, {"WEBEX_TOKEN": "   "}, clear=True)
    def test_only_spaces_returns_none(self):
        self.assertIsNone(config.get_setting("WEBEX_TOKEN"))

    @mock.patch.dict(os.environ, {"GITHUB_REPO": "  owner/repo\t "},
                     clear=True)
    def test_whitespace_is_trimmed(self):
        self.assertEqual(config.get_setting("GITHUB_REPO"), "owner/repo")

    @mock.patch.dict(os.environ, {}, clear=True)
    def test_bad_name_returns_default_without_raising(self):
        self.assertEqual(config.get_setting(None, "fallback"), "fallback")


if __name__ == "__main__":
    unittest.main()
