"""Unified BrowserEngine facade integrating TabManager, ActionLogger, and ConsistencyChecker."""

from engine.logger import ActionLogger
from engine.tab_manager import TabManager
from engine.validator import ConsistencyChecker


class BrowserEngine:
    """Coordinates browser navigation, tab cycling, action logging, and consistency checking."""

    def __init__(self) -> None:
        self.tab_manager = TabManager()
        self.logger = ActionLogger()
        self.validator = ConsistencyChecker()
        self._history_entries: list[dict] = []
        self._deleted_future_branches: list[dict] = []
        self._latest_validation: dict = self.validator.validate(self.tab_manager, action_number=0)

    def _record_history_event(
        self,
        event_type: str,
        tab_id: int,
        url: str,
        action_number: int,
        detail: str,
    ) -> None:
        """Append a chronological browsing history event (including deleted future)."""
        self._history_entries.append({
            "entry_number": len(self._history_entries) + 1,
            "action_number": action_number,
            "tab_id": tab_id,
            "event_type": event_type,
            "url": url,
            "detail": detail,
        })

    def _finalize_operation(
        self,
        action_type: str,
        success: bool,
        message: str,
        url: str | None = None,
        tab_id: int | None = None,
    ) -> dict:
        """Record action in the log and run consistency validation."""
        log_entry = self.logger.record(
            action_type=action_type,
            success=success,
            description=message,
            url=url,
            tab_id=tab_id,
        )
        self._latest_validation = self.validator.validate(
            self.tab_manager,
            action_number=log_entry["action_number"],
        )
        return {
            "success": success,
            "message": message,
            "action": log_entry,
            "validation": dict(self._latest_validation),
            "state": self.tab_manager.get_state(),
        }

    def visit(self, url: object) -> dict:
        """Visit a URL in the active tab, log the action, and validate state."""
        active_tab_id = self.tab_manager.active_tab_id
        active_tab = self.tab_manager.get_active_tab()
        prior_deleted_count = len(active_tab.history.deleted_future_branches)

        success, message, normalized_url = self.tab_manager.visit(url)
        logged_url = normalized_url if success else (url if isinstance(url, str) else None)
        detail = f"[Tab {active_tab_id}] {message}"
        result = self._finalize_operation(
            action_type="VISIT",
            success=success,
            message=detail,
            url=logged_url,
            tab_id=active_tab_id,
        )

        deleted_future_event = None
        if success and normalized_url is not None:
            action_num = result["action"]["action_number"]
            new_branches = active_tab.history.deleted_future_branches[prior_deleted_count:]
            for branch in new_branches:
                branch_record = {
                    "branch_number": len(self._deleted_future_branches) + 1,
                    "action_number": action_num,
                    "tab_id": active_tab_id,
                    "from_page": branch["from_page"],
                    "replaced_by": branch["replaced_by"],
                    "discarded_pages": list(branch["discarded_pages"]),
                }
                self._deleted_future_branches.append(branch_record)
                deleted_future_event = dict(branch_record)
                for discarded_url in branch["discarded_pages"]:
                    self._record_history_event(
                        event_type="DELETED_FUTURE",
                        tab_id=active_tab_id,
                        url=discarded_url,
                        action_number=action_num,
                        detail=f"Cleared from forward stack when visiting {branch['replaced_by']}.",
                    )

            self._record_history_event(
                event_type="VISIT",
                tab_id=active_tab_id,
                url=normalized_url,
                action_number=action_num,
                detail=message,
            )

        result["deleted_future_event"] = deleted_future_event
        return result

    def back(self) -> dict:
        """Navigate back in the active tab, log the action, and validate state."""
        active_tab_id = self.tab_manager.active_tab_id
        success, message, page_url = self.tab_manager.back()
        detail = f"[Tab {active_tab_id}] {message}"
        result = self._finalize_operation(
            action_type="BACK",
            success=success,
            message=detail,
            url=page_url,
            tab_id=active_tab_id,
        )
        if success and page_url is not None:
            self._record_history_event(
                event_type="BACK",
                tab_id=active_tab_id,
                url=page_url,
                action_number=result["action"]["action_number"],
                detail=message,
            )
        return result

    def forward(self) -> dict:
        """Navigate forward in the active tab, log the action, and validate state."""
        active_tab_id = self.tab_manager.active_tab_id
        success, message, page_url = self.tab_manager.forward()
        detail = f"[Tab {active_tab_id}] {message}"
        result = self._finalize_operation(
            action_type="FORWARD",
            success=success,
            message=detail,
            url=page_url,
            tab_id=active_tab_id,
        )
        if success and page_url is not None:
            self._record_history_event(
                event_type="FORWARD",
                tab_id=active_tab_id,
                url=page_url,
                action_number=result["action"]["action_number"],
                detail=message,
            )
        return result

    def reload(self) -> dict:
        """Reload the current page in the active tab without modifying history stacks."""
        active_tab_id = self.tab_manager.active_tab_id
        success, message, page_url = self.tab_manager.reload()
        detail = f"[Tab {active_tab_id}] {message}"
        result = self._finalize_operation(
            action_type="RELOAD",
            success=success,
            message=detail,
            url=page_url,
            tab_id=active_tab_id,
        )
        if success and page_url is not None:
            self._record_history_event(
                event_type="RELOAD",
                tab_id=active_tab_id,
                url=page_url,
                action_number=result["action"]["action_number"],
                detail=message,
            )
        return result

    def open_tab(self) -> dict:
        """Open a new tab, make it active, log the action, and validate state."""
        success, message, new_tab_id = self.tab_manager.open_tab()
        return self._finalize_operation(
            action_type="OPEN_TAB",
            success=success,
            message=message,
            url=None,
            tab_id=new_tab_id,
        )

    def switch_tab(self, tab_id: object) -> dict:
        """Switch to the specified tab ID, log the action, and validate state."""
        success, message, target_id = self.tab_manager.switch_tab(tab_id)
        active_tab = self.tab_manager.tabs.get(target_id) if target_id is not None else None
        current_url = active_tab.history.current_page if active_tab else None
        logged_tab_id = target_id if target_id is not None else (tab_id if isinstance(tab_id, int) and not isinstance(tab_id, bool) else None)
        return self._finalize_operation(
            action_type="SWITCH_TAB",
            success=success,
            message=message,
            url=current_url,
            tab_id=logged_tab_id,
        )

    def get_state(self) -> dict:
        """Return full browser state."""
        return self.tab_manager.get_state()

    def get_logs(self) -> list[dict]:
        """Return all recorded action log entries."""
        return self.logger.get_logs()

    def get_history(self, tab_id: int | None = None) -> dict:
        """Return complete browsing history including deleted future branches."""
        if tab_id is not None:
            entries = [dict(e) for e in self._history_entries if e["tab_id"] == tab_id]
            deleted_branches = [dict(b) for b in self._deleted_future_branches if b["tab_id"] == tab_id]
        else:
            entries = [dict(e) for e in self._history_entries]
            deleted_branches = [dict(b) for b in self._deleted_future_branches]

        deleted_future_count = sum(len(b["discarded_pages"]) for b in deleted_branches)
        return {
            "entries": entries,
            "deleted_future": deleted_branches,
            "deleted_future_count": deleted_future_count,
            "total_entries": len(entries),
        }

    def get_latest_validation(self) -> dict:
        """Return the most recent consistency check report."""
        return dict(self._latest_validation)

    def validate_now(self) -> dict:
        """Run consistency check immediately against current browser state."""
        self._latest_validation = self.validator.validate(
            self.tab_manager,
            action_number=self.logger.count,
        )
        return dict(self._latest_validation)
