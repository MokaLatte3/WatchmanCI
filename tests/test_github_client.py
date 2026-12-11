"""Tests for github_client.get_commit_info. No real network calls."""

import os
import unittest
from unittest import mock

import requests

import github_client

REPO = "octo-team/watchman-ci"
FULL_SHA = "a1b2c3d4e5f60718293a4b5c6d7e8f9012345678"
COMMIT_URL = f"https://github.com/{REPO}/commit/{FULL_SHA}"


def make_commit(message="Fix login timeout", author="Jamie Reyes"):
    """Return a GitHub commit body like the real API sends."""
    return {
        "sha": FULL_SHA,
        "html_url": COMMIT_URL,
        "commit": {
            "author": {"name": author, "email": "jamie@example.com"},
            "message": message,
        },
    }


def make_response(status=200, body=None, bad_json=False):
    """Return a fake requests.Response."""
    response = mock.Mock()
    response.status_code = status
    if bad_json:
        response.json.side_effect = requests.exceptions.JSONDecodeError(
            "Expecting value", "<html>", 0)
    else:
        response.json.return_value = body
    return response


NA_RESULT = {
    "sha": FULL_SHA[:7],
    "author": "N/A",
    "message": "N/A",
    "url": "N/A",
}


@mock.patch.dict(os.environ, {}, clear=True)
@mock.patch("github_client.requests.get")
class GetCommitInfoTests(unittest.TestCase):

    def test_success_maps_all_fields(self, mock_get):
        mock_get.return_value = make_response(body=make_commit())

        result = github_client.get_commit_info(REPO, FULL_SHA)

        self.assertEqual(result, {
            "sha": "a1b2c3d",
            "author": "Jamie Reyes",
            "message": "Fix login timeout",
            "url": COMMIT_URL,
        })

    def test_calls_commit_endpoint_with_timeout(self, mock_get):
        mock_get.return_value = make_response(body=make_commit())

        github_client.get_commit_info(REPO, FULL_SHA)

        mock_get.assert_called_once()
        args, kwargs = mock_get.call_args
        self.assertEqual(
            args[0],
            f"https://api.github.com/repos/{REPO}/commits/{FULL_SHA}")
        self.assertEqual(kwargs["timeout"], 10)
        self.assertEqual(kwargs["headers"]["Accept"],
                         "application/vnd.github+json")

    def test_404_returns_fallback(self, mock_get):
        mock_get.return_value = make_response(status=404,
                                              body={"message": "Not Found"})

        self.assertEqual(github_client.get_commit_info(REPO, FULL_SHA),
                         NA_RESULT)

    def test_timeout_returns_fallback(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout()

        self.assertEqual(github_client.get_commit_info(REPO, FULL_SHA),
                         NA_RESULT)

    def test_connection_error_returns_fallback(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError()

        self.assertEqual(github_client.get_commit_info(REPO, FULL_SHA),
                         NA_RESULT)

    def test_invalid_json_returns_fallback(self, mock_get):
        mock_get.return_value = make_response(bad_json=True)

        self.assertEqual(github_client.get_commit_info(REPO, FULL_SHA),
                         NA_RESULT)

    def test_json_that_is_not_an_object_returns_fallback(self, mock_get):
        mock_get.return_value = make_response(body=["not", "a", "dict"])

        self.assertEqual(github_client.get_commit_info(REPO, FULL_SHA),
                         NA_RESULT)

    def test_missing_author_gives_na_for_author_only(self, mock_get):
        body = make_commit()
        del body["commit"]["author"]
        mock_get.return_value = make_response(body=body)

        result = github_client.get_commit_info(REPO, FULL_SHA)

        self.assertEqual(result["author"], "N/A")
        self.assertEqual(result["message"], "Fix login timeout")
        self.assertEqual(result["url"], COMMIT_URL)

    def test_missing_commit_object_gives_na_author_and_message(self, mock_get):
        body = make_commit()
        del body["commit"]
        mock_get.return_value = make_response(body=body)

        result = github_client.get_commit_info(REPO, FULL_SHA)

        self.assertEqual(result["author"], "N/A")
        self.assertEqual(result["message"], "N/A")
        self.assertEqual(result["sha"], "a1b2c3d")

    def test_multiline_message_keeps_first_line(self, mock_get):
        message = "Add retry to Webex client\n\nRetries once on 429.\nRefs #12"
        mock_get.return_value = make_response(body=make_commit(message))

        result = github_client.get_commit_info(REPO, FULL_SHA)

        self.assertEqual(result["message"], "Add retry to Webex client")

    def test_token_header_present_when_set(self, mock_get):
        mock_get.return_value = make_response(body=make_commit())

        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "test-token"},
                             clear=True):
            github_client.get_commit_info(REPO, FULL_SHA)

        headers = mock_get.call_args.kwargs["headers"]
        self.assertEqual(headers["Authorization"], "Bearer test-token")

    def test_token_header_absent_when_not_set(self, mock_get):
        mock_get.return_value = make_response(body=make_commit())

        github_client.get_commit_info(REPO, FULL_SHA)

        headers = mock_get.call_args.kwargs["headers"]
        self.assertNotIn("Authorization", headers)

    def test_empty_token_is_not_sent(self, mock_get):
        mock_get.return_value = make_response(body=make_commit())

        with mock.patch.dict(os.environ, {"GITHUB_TOKEN": "  "}, clear=True):
            github_client.get_commit_info(REPO, FULL_SHA)

        headers = mock_get.call_args.kwargs["headers"]
        self.assertNotIn("Authorization", headers)

    def test_empty_sha_skips_request(self, mock_get):
        result = github_client.get_commit_info(REPO, "")

        mock_get.assert_not_called()
        self.assertEqual(result, {
            "sha": "N/A", "author": "N/A", "message": "N/A", "url": "N/A",
        })

    def test_missing_repo_skips_request(self, mock_get):
        result = github_client.get_commit_info(None, FULL_SHA)

        mock_get.assert_not_called()
        self.assertEqual(result, NA_RESULT)


if __name__ == "__main__":
    unittest.main()
