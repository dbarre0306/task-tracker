import re

_TASK_KEY = re.compile(r"(?P<project>[A-Z]+)-(?P<number>[1-9][0-9]{0,8})")


def parse_task_key(key: str) -> tuple[str, int] | None:
    """Split a key like `API-7` into its project key and number, or None if it is not one.

    Numbers start at 1, have no leading zeros and stay within a database integer.
    """
    match = _TASK_KEY.fullmatch(key)
    return (match["project"], int(match["number"])) if match else None
