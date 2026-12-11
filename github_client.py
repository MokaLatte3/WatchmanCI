"""Look up commit details from the GitHub REST API."""

import requests

import config

API_URL = "https://api.github.com/repos/{repo}/commits/{sha}"


def _clean(value):
    """Return value as a trimmed string, or None if it is not usable text."""
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def _fallback(sha):
    """Build the result used when GitHub gives us nothing: all "N/A"."""
    sha = _clean(sha)
    return {
        "sha": sha[:7] if sha else "N/A",
        "author": "N/A",
        "message": "N/A",
        "url": "N/A",
    }


def _dig(data, *keys):
    """Follow keys through nested dicts. Return None if any step is missing."""
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def _build_headers():
    """Return request headers, with the token only when one is set."""
    headers = {"Accept": "application/vnd.github+json"}
    token = config.get_setting("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def get_commit_info(repo, sha):
    """Return sha, author, message and url for one commit.

    Never raises. Anything GitHub cannot give us comes back as "N/A",
    except "sha", which falls back to the first 7 characters of sha.
    """
    result = _fallback(sha)
    repo = _clean(repo)
    sha = _clean(sha)
    if not repo or not sha:
        return result

    url = API_URL.format(repo=repo, sha=sha)
    try:
        response = requests.get(url, headers=_build_headers(), timeout=10)
        if response.status_code != 200:
            return result
        data = response.json()
    except (requests.RequestException, ValueError):
        # Timeout, connection error, or a body that is not valid JSON.
        return result

    full_sha = _clean(_dig(data, "sha"))
    if full_sha:
        result["sha"] = full_sha[:7]

    author = _clean(_dig(data, "commit", "author", "name"))
    if author:
        result["author"] = author

    message = _clean(_dig(data, "commit", "message"))
    if message:
        result["message"] = message.splitlines()[0].strip()

    link = _clean(_dig(data, "html_url"))
    if link:
        result["url"] = link

    return result
