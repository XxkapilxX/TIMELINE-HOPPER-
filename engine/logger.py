class ActionLogger:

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
        return [dict(entry) for entry in self._entries]

    @property
    def count(self) -> int:
        return len(self._entries)
