from datetime import datetime, timezone


def now_iso() -> str:
    """Return current local time as an ISO 8601 string with UTC offset."""
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
