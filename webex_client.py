"""Send messages to a Webex space."""
import time
import requests
import config

# webex api endpoints
WEBEX_URL = "https://webexapis.com/v1/messages"
ROOMS_URL = "https://webexapis.com/v1/rooms"

# retry settings
MAX_ATTEMPTS = 3          # try sending up to 3 times
DEFAULT_RETRY_AFTER = 2   # wait this long on 429 if webex gives no header
MAX_RETRY_AFTER = 10      # never wait longer than this, so jenkins isn't stuck
SERVER_ERROR_WAIT = 2     # wait this long after a 5xx error


def _retry_after_seconds(response):
    """Read the Retry-After header, kept between 0 and MAX_RETRY_AFTER."""
    try:
        # the header is text, so turn it into a number
        value = float(response.headers.get("Retry-After", DEFAULT_RETRY_AFTER))
    except (TypeError, ValueError):
        # header was junk, just use the default
        value = DEFAULT_RETRY_AFTER
    # no negative waits and no waits over the max
    return max(0, min(value, MAX_RETRY_AFTER))


def send_message(text, room_id=None):
    """Post a markdown message. Returns True only if Webex replied 200."""
    try:
        # settings always come from config, never hardcoded
        token = config.get_setting("WEBEX_TOKEN")
        # room_id argument wins over the env setting
        room = room_id or config.get_setting("WEBEX_ROOM_ID")
        if not token or not room:
            # nothing to send with, so don't even try
            return False

        headers = {
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
        }
        body = {"roomId": room, "markdown": text}

        for attempt in range(1, MAX_ATTEMPTS + 1):
            response = requests.post(WEBEX_URL, headers=headers,
                                     json=body, timeout=10)
            code = response.status_code
            if code == 200:
                # message went through
                return True

            # only rate limits and server errors are worth retrying
            if code == 429:
                wait = _retry_after_seconds(response)
            elif 500 <= code < 600:
                wait = SERVER_ERROR_WAIT
            else:
                # 401, 404 etc won't fix themselves, so stop here
                return False

            # no point waiting after the last attempt
            if attempt < MAX_ATTEMPTS:
                time.sleep(wait)

        # all attempts failed
        return False
    except Exception:
        # network errors, timeouts, anything else: never crash the build
        return False


def list_rooms():
    """Return the spaces the bot is in as [{"title", "id"}].

    Used once during setup to find WEBEX_ROOM_ID. The bot must be
    added to the space first. Any failure returns an empty list.
    """
    try:
        token = config.get_setting("WEBEX_TOKEN")
        if not token:
            return []

        headers = {"Authorization": "Bearer " + token}
        response = requests.get(ROOMS_URL, headers=headers, timeout=10)
        if response.status_code != 200:
            # bad token or webex problem
            return []

        rooms = []
        # webex puts the spaces under "items"
        for item in response.json().get("items", []):
            if isinstance(item, dict):
                # keep just the two things we need
                rooms.append({"title": item.get("title", "N/A"),
                              "id": item.get("id", "N/A")})
        return rooms
    except Exception:
        # network error or bad json
        return []


if __name__ == "__main__":
    # setup helper: set WEBEX_TOKEN first, then run python webex_client.py
    found = list_rooms()
    if not found:
        print("No spaces found. Check WEBEX_TOKEN and that the bot "
              "was added to the space.")
    # print each space so you can copy the right room id
    for room in found:
        print(room["title"] + "  ->  " + room["id"])
