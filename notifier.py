"""Build the markdown text for a build notification."""

# shown whenever a value is missing
NA = "N/A"


def _value(data, key):
    """Get a non-empty value from a dict, or N/A."""
    # commit info might not even be a dict if the github call failed
    if not isinstance(data, dict):
        return NA
    value = data.get(key)
    # treat None and blank strings the same as missing
    if value is None or str(value).strip() == "":
        return NA
    return str(value)


def _duration_text(duration_s):
    """Show seconds like 12.3s, or N/A if not a number."""
    try:
        # the "s" goes here so we never end up with "N/As"
        return "{:.1f}s".format(float(duration_s))
    except (TypeError, ValueError):
        return NA


def format_build_message(status, job, build, branch, commit,
                         duration_s, build_url):
    """Return the markdown message for one Jenkins build."""
    try:
        # green check for success, red x for anything else
        icon = "✅" if status == "SUCCESS" else "❌"

        # one line per detail, joined with newlines at the end
        lines = [
            "**{} Watchman CI | Build {}**: {} #{}".format(
                icon, status, job, build),
            "Branch: {}".format(branch),
            "Commit: `{}` {} (by {})".format(
                _value(commit, "sha"),
                _value(commit, "message"),
                _value(commit, "author")),
            "Duration: {}".format(_duration_text(duration_s)),
            "[View build]({})".format(build_url),
        ]
        return "\n".join(lines)
    except Exception:
        # should never happen, but still return something instead of crashing
        return "**❌ Watchman CI | Build {}**".format(status)
