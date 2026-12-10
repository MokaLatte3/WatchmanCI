import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import notify

ARGV = ["--status", "SUCCESS", "--job", "watchman-ci", "--build", "7",
        "--branch", "origin/main", "--sha", "abc1234def5678",
        "--duration-ms", "4200", "--url", "http://jenkins/7"]

ENV = {
    "GITHUB_REPO": "owner/repo",
    "WEBEX_TOKEN": "fake-token",
    "WEBEX_ROOM_ID": "fake-room",
}


def fake_response(status, data=None):
    resp = MagicMock()
    resp.status_code = status
    resp.json.return_value = data or {}
    resp.headers = {}
    return resp


GITHUB_COMMIT = {
    "sha": "abc1234def5678",
    "commit": {"author": {"name": "Red"}, "message": "Add config\n\nlonger text"},
    "html_url": "http://github.com/owner/repo/commit/abc1234",
}


class TestIntegration(unittest.TestCase):

    def setUp(self):
        # run inside a temp folder so build_history.json is not the real one
        self.tmp = tempfile.TemporaryDirectory()
        self.old_cwd = os.getcwd()
        os.chdir(self.tmp.name)
        self.addCleanup(self.cleanup)

    def cleanup(self):
        os.chdir(self.old_cwd)
        self.tmp.cleanup()

    def test_full_run_success(self):
        with patch.dict(os.environ, ENV), \
             patch("requests.get", return_value=fake_response(200, GITHUB_COMMIT)), \
             patch("requests.post", return_value=fake_response(200)) as post:
            code = notify.main(ARGV)

        self.assertEqual(code, 0)
        post.assert_called_once()

        with open("build_history.json") as f:
            saved = json.load(f)
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["status"], "SUCCESS")
        self.assertEqual(saved[0]["author"], "Red")
        self.assertEqual(saved[0]["message"], "Add config")

    def test_webex_401_returns_1(self):
        with patch.dict(os.environ, ENV), \
             patch("requests.get", return_value=fake_response(200, GITHUB_COMMIT)), \
             patch("requests.post", return_value=fake_response(401)):
            code = notify.main(ARGV)
        self.assertEqual(code, 1)

    def test_github_down_still_sends(self):
        with patch.dict(os.environ, ENV), \
             patch("requests.get", return_value=fake_response(404)), \
             patch("requests.post", return_value=fake_response(200)):
            code = notify.main(ARGV)
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()