"""Action logging system for recording every browser navigation and tab operation."""


class ActionLogger:
    """Stores sequential action logs in a Python list."""

    def __init__(self) -> None:
        self._entries: list[dict] = []

    def record(
        self,
        action_type: str,
        success: bool,
        description: str,
        url: str | None = None,
        tab_id: int | None = None,
    ) -> dict:
        """Record a user action and return the created log entry."""
        entry = {
            "action_number": len(self._entries) + 1,
            "action_type": action_type,
            "url": url,
            "tab_id": tab_id,
            "result": "SUCCESS" if success else "FAILURE",
            "description": description,
        }
        self._entries.append(entry)
        return dict(entry)

    def get_logs(self) -> list[dict]:
        """Return all recorded log entries in chronological order."""
        return [dict(entry) for entry in self._entries]

    @property
    def count(self) -> int:
        """Return the total number of logged actions."""
        return len(self._entries)
