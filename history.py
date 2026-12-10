
import json


def _read(path):
    # Read existing build history from the JSON file.
    # Return an empty list if the file is missing, corrupted, or invalid.
    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data if isinstance(data, list) else []

    except Exception:
        return []


def record_build(entry, path="build_history.json"):
    # Load existing records and append the new build entry.
    # Save the updated history with an indentation of 2.
    # Return True if successful, otherwise False.
    try:
        history = _read(path)
        history.append(entry)

        with open(path, "w", encoding="utf-8") as file:
            json.dump(history, file, indent=2)

        return True

    except Exception:
        return False


def load_history(limit=20, path="build_history.json"):
    # Load build records and return the newest entries first.
    # Limit the number of returned records.
    # Return an empty list if an error occurs.
    try:
        history = _read(path)

        return list(reversed(history))[:max(0, limit)]

    except Exception:
        return []


def stats(path="build_history.json"):
    # Calculate the total number of builds.
    # Count successful and failed builds separately.
    try:
        history = _read(path)

        total = len(history)

        passed = sum(
            1 for entry in history
            if isinstance(entry, dict)
            and entry.get("status") == "SUCCESS"
        )

        failed = sum(
            1 for entry in history
            if isinstance(entry, dict)
            and entry.get("status") == "FAILURE"
        )

        # Calculate success rate and round to one decimal place.
        # Avoid division by zero when there are no builds.
        success_rate = (
            round(passed / total * 100, 1) if total else 0.0
        )

        return {
            "total": total,
            "passed": passed,
            "failed": failed,
            "success_rate": success_rate
        }

    except Exception:
        # Return default statistics if an error occurs.
        return {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "success_rate": 0.0
        }
