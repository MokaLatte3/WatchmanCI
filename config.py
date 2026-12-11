"""Read Watchman CI settings from environment variables."""

import os


def get_setting(name, default=None):
    """Return the trimmed value of an environment variable.

    Returns default when the variable is missing, empty or only spaces.
    """
    if not isinstance(name, str):
        return default
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip()
