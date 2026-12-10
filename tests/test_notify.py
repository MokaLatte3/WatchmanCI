import io
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

import notify

COMMIT = {"sha": "abc1234", "author": "Red", "message": "Add config", "url": "http://x"}

BASE = ["--status", "SUCCESS", "--job", "watchman-ci", "--build", "7",
        "--branch", "origin/main", "--sha", "abc1234def",
        "--duration-ms", "4200", "--url", "http://jenkins/7"]


def run(argv, sent=True):
    with patch("notify.config.get_setting", return_value="owner/repo"), \
         patch("notify.github_client.get_commit_info", return_value=COMMIT) as get_commit, \
         patch("notify.notifier.format_build_message", return_value="msg") as fmt, \
         patch("notify.webex_client.send_message", return_value=sent) as send, \
         patch("notify.history.record_build", return_value=True) as record:
        code = notify.main(argv)
    return code, get_commit, fmt, send, record


class TestNotify(unittest.TestCase):

    def test_sent_returns_0(self):
        code, *_ = run(BASE, sent=True)
        self.assertEqual(code, 0)

    def test_not_sent_returns_1(self):
        code, *_ = run(BASE, sent=False)
        self.assertEqual(code, 1)

    def test_bad_status_exits_2(self):
        argv = list(BASE)
        argv[1] = "MAYBE"
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                notify.main(argv)
        self.assertEqual(cm.exception.code, 2)

    def test_missing_argument_exits_2(self):
        with redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as cm:
                notify.main(["--status", "SUCCESS"])
        self.assertEqual(cm.exception.code, 2)

    def test_origin_prefix_removed(self):
        _, _, fmt, _, _ = run(BASE)
        self.assertEqual(fmt.call_args[0][3], "main")

    def test_duration_converted_to_seconds(self):
        _, _, fmt, _, _ = run(BASE)
        self.assertEqual(fmt.call_args[0][5], 4.2)

    def test_commit_looked_up_with_full_sha(self):
        _, get_commit, _, _, _ = run(BASE)
        get_commit.assert_called_once_with("owner/repo", "abc1234def")

    def test_record_build_has_all_keys(self):
        _, _, _, _, record = run(BASE)
        entry = record.call_args[0][0]
        keys = {"timestamp", "job", "build", "status", "branch",
                "sha", "author", "message", "duration_s"}
        self.assertEqual(set(entry.keys()), keys)
        self.assertEqual(entry["branch"], "main")
        self.assertEqual(entry["author"], "Red")

    def test_history_saved_even_if_webex_fails(self):
        _, _, _, _, record = run(BASE, sent=False)
        record.assert_called_once()


if __name__ == "__main__":
    unittest.main()