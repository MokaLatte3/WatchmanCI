"""Tests for webex_client. All network calls are mocked."""

import unittest
from unittest import mock
import requests
import webex_client

# fake settings used by most tests
SETTINGS = {"WEBEX_TOKEN": "test-token", "WEBEX_ROOM_ID": "room-from-env"}


def fake_setting(values):
    """Build a stand-in for config.get_setting from a dict."""
    def get_setting(name, default=None):
        return values.get(name) or default
    return get_setting


def fake_response(code, headers=None):
    """Build a fake HTTP response with a status code and headers."""
    response = mock.Mock()
    response.status_code = code
    response.headers = headers or {}
    return response


# patch post, sleep and settings for every test in this class
@mock.patch("webex_client.time.sleep")
@mock.patch("webex_client.requests.post")
@mock.patch("webex_client.config.get_setting",
            side_effect=fake_setting(SETTINGS))
class SendMessageTest(unittest.TestCase):

    def test_200_returns_true(self, get_setting, post, sleep):
        # happy path, one call and done
        post.return_value = fake_response(200)
        self.assertTrue(webex_client.send_message("hello"))
        self.assertEqual(post.call_count, 1)

    def test_401_returns_false_without_retry(self, get_setting, post, sleep):
        # bad token shouldn't be retried
        post.return_value = fake_response(401)
        self.assertFalse(webex_client.send_message("hello"))
        self.assertEqual(post.call_count, 1)
        sleep.assert_not_called()

    def test_missing_token_returns_false(self, get_setting, post, sleep):
        # no token means we never call webex
        get_setting.side_effect = fake_setting({"WEBEX_ROOM_ID": "room"})
        self.assertFalse(webex_client.send_message("hello"))
        post.assert_not_called()

    def test_missing_room_returns_false(self, get_setting, post, sleep):
        # no room means we never call webex
        get_setting.side_effect = fake_setting({"WEBEX_TOKEN": "tok"})
        self.assertFalse(webex_client.send_message("hello"))
        post.assert_not_called()

    def test_room_id_argument_overrides_setting(self, get_setting, post,
                                                sleep):
        # the room_id argument should be used instead of the env one
        post.return_value = fake_response(200)
        self.assertTrue(webex_client.send_message("hello", room_id="my-room"))
        body = post.call_args.kwargs["json"]
        self.assertEqual(body["roomId"], "my-room")

    def test_room_id_argument_works_without_room_setting(self, get_setting,
                                                         post, sleep):
        # room_id argument alone is enough, env room not needed
        get_setting.side_effect = fake_setting({"WEBEX_TOKEN": "tok"})
        post.return_value = fake_response(200)
        self.assertTrue(webex_client.send_message("hello", room_id="my-room"))

    def test_429_then_200_returns_true(self, get_setting, post, sleep):
        # rate limited once, then it goes through
        post.side_effect = [fake_response(429, {"Retry-After": "3"}),
                            fake_response(200)]
        self.assertTrue(webex_client.send_message("hello"))
        self.assertEqual(post.call_count, 2)
        sleep.assert_called_once_with(3)

    def test_429_without_header_waits_default(self, get_setting, post, sleep):
        # no Retry-After header, so wait the default 2 seconds
        post.side_effect = [fake_response(429), fake_response(200)]
        self.assertTrue(webex_client.send_message("hello"))
        sleep.assert_called_once_with(2)

    def test_429_long_wait_is_capped(self, get_setting, post, sleep):
        # webex asks for 60s but we only wait 10
        post.side_effect = [fake_response(429, {"Retry-After": "60"}),
                            fake_response(200)]
        self.assertTrue(webex_client.send_message("hello"))
        sleep.assert_called_once_with(10)

    def test_500_three_times_returns_false(self, get_setting, post, sleep):
        # server keeps failing, give up after 3 tries
        post.return_value = fake_response(500)
        self.assertFalse(webex_client.send_message("hello"))
        self.assertEqual(post.call_count, 3)
        sleep.assert_called_with(2)

    def test_connection_error_returns_false(self, get_setting, post, sleep):
        # no internet shouldn't crash anything
        post.side_effect = requests.exceptions.ConnectionError()
        self.assertFalse(webex_client.send_message("hello"))

    def test_timeout_returns_false(self, get_setting, post, sleep):
        # slow webex shouldn't crash anything either
        post.side_effect = requests.exceptions.Timeout()
        self.assertFalse(webex_client.send_message("hello"))

    def test_sends_correct_url_headers_and_body(self, get_setting, post,
                                                sleep):
        # check the exact request that goes out
        post.return_value = fake_response(200)
        webex_client.send_message("**hi**")
        post.assert_called_once_with(
            "https://webexapis.com/v1/messages",
            headers={"Authorization": "Bearer test-token",
                     "Content-Type": "application/json"},
            json={"roomId": "room-from-env", "markdown": "**hi**"},
            timeout=10,
        )


# same idea for list_rooms, but it uses requests.get
@mock.patch("webex_client.requests.get")
@mock.patch("webex_client.config.get_setting",
            side_effect=fake_setting(SETTINGS))
class ListRoomsTest(unittest.TestCase):

    def test_returns_titles_and_ids(self, get_setting, get):
        # only title and id should be kept from each space
        response = fake_response(200)
        response.json.return_value = {"items": [
            {"title": "Team Space", "id": "room-1", "type": "group"},
            {"title": "Bot DM", "id": "room-2", "type": "direct"},
        ]}
        get.return_value = response
        self.assertEqual(webex_client.list_rooms(), [
            {"title": "Team Space", "id": "room-1"},
            {"title": "Bot DM", "id": "room-2"},
        ])

    def test_sends_correct_url_headers_and_timeout(self, get_setting, get):
        # check the exact request that goes out
        get.return_value = fake_response(200)
        get.return_value.json.return_value = {"items": []}
        webex_client.list_rooms()
        get.assert_called_once_with(
            "https://webexapis.com/v1/rooms",
            headers={"Authorization": "Bearer test-token"},
            timeout=10,
        )

    def test_missing_token_returns_empty(self, get_setting, get):
        # no token, no call
        get_setting.side_effect = fake_setting({})
        self.assertEqual(webex_client.list_rooms(), [])
        get.assert_not_called()

    def test_401_returns_empty(self, get_setting, get):
        # bad token gives an empty list
        get.return_value = fake_response(401)
        self.assertEqual(webex_client.list_rooms(), [])

    def test_connection_error_returns_empty(self, get_setting, get):
        # network error gives an empty list
        get.side_effect = requests.exceptions.ConnectionError()
        self.assertEqual(webex_client.list_rooms(), [])

    def test_bad_json_returns_empty(self, get_setting, get):
        # webex sent something that isn't json
        get.return_value = fake_response(200)
        get.return_value.json.side_effect = ValueError("not json")
        self.assertEqual(webex_client.list_rooms(), [])


if __name__ == "__main__":
    unittest.main()
