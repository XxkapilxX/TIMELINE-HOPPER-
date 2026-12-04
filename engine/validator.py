"""Consistency validation system for verifying browser state invariants."""

from engine.history import TabHistory, is_valid_url
from engine.tab_manager import Tab, TabManager


class ConsistencyChecker:
    """Validates browser state invariants without silently mutating broken state."""

    def validate(self, tab_manager: TabManager, action_number: int = 0) -> dict:
        """Run all 6 consistency checks on the given TabManager."""
        checks = [
            self._check_unique_tab_ids(tab_manager),
            self._check_active_tab_exists(tab_manager),
            self._check_valid_stacks(tab_manager),
            self._check_valid_page_entries(tab_manager),
            self._check_independent_histories(tab_manager),
            self._check_overall_browser_state(tab_manager),
        ]

        failures = [f"{c['name']}: {c['detail']}" for c in checks if not c["passed"]]
        passed = len(failures) == 0
        status = "PASS" if passed else "FAIL"
        summary = (
            "All 6 consistency checks passed."
            if passed
            else f"{len(failures)} consistency check(s) failed: " + "; ".join(failures)
        )

        return {
            "status": status,
            "passed": passed,
            "summary": summary,
            "checks": checks,
            "failures": failures,
            "checked_at_action": action_number,
        }

    def _check_unique_tab_ids(self, tab_manager: TabManager) -> dict:
        name = "Unique Tab IDs"
        if not isinstance(tab_manager.tabs, dict):
            return {"id": 1, "name": name, "passed": False, "detail": "Tab collection is not a dictionary."}

        seen_ids: set[int] = set()
        for key_id, tab in tab_manager.tabs.items():
            if not isinstance(tab, Tab):
                return {"id": 1, "name": name, "passed": False, "detail": f"Entry {key_id} is not a Tab instance."}
            if isinstance(tab.tab_id, bool) or not isinstance(tab.tab_id, int) or tab.tab_id <= 0:
                return {"id": 1, "name": name, "passed": False, "detail": f"Invalid tab ID: {tab.tab_id!r}."}
            if key_id != tab.tab_id:
                return {
                    "id": 1,
                    "name": name,
                    "passed": False,
                    "detail": f"Dictionary key {key_id} does not match tab.tab_id {tab.tab_id}.",
                }
            if tab.tab_id in seen_ids:
                return {"id": 1, "name": name, "passed": False, "detail": f"Duplicate tab ID detected: {tab.tab_id}."}
            seen_ids.add(tab.tab_id)

        if len(tab_manager.tab_order) != len(set(tab_manager.tab_order)):
            return {"id": 1, "name": name, "passed": False, "detail": "Duplicate tab IDs found in tab_order list."}
        if set(tab_manager.tab_order) != seen_ids:
            return {
                "id": 1,
                "name": name,
                "passed": False,
                "detail": "tab_order list does not match the keys in tabs dictionary.",
            }

        return {"id": 1, "name": name, "passed": True, "detail": f"All {len(seen_ids)} tab ID(s) are unique."}

    def _check_active_tab_exists(self, tab_manager: TabManager) -> dict:
        name = "Active Tab Exists"
        active_id = tab_manager.active_tab_id
        if isinstance(active_id, bool) or not isinstance(active_id, int):
            return {"id": 2, "name": name, "passed": False, "detail": f"Active tab ID {active_id!r} is not an integer."}
        if not isinstance(tab_manager.tabs, dict) or active_id not in tab_manager.tabs:
            return {
                "id": 2,
                "name": name,
                "passed": False,
                "detail": f"Active tab ID {active_id} does not exist in open tabs.",
            }
        return {"id": 2, "name": name, "passed": True, "detail": f"Active Tab {active_id} exists in open tabs."}

    def _check_valid_stacks(self, tab_manager: TabManager) -> dict:
        name = "Valid Back & Forward Stacks"
        if not isinstance(tab_manager.tabs, dict):
            return {"id": 3, "name": name, "passed": False, "detail": "Tab collection is invalid."}

        for tid, tab in tab_manager.tabs.items():
            if not isinstance(tab, Tab) or not isinstance(tab.history, TabHistory):
                return {"id": 3, "name": name, "passed": False, "detail": f"Tab {tid} has an invalid history object."}
            h = tab.history
            if not isinstance(h.back_stack, list) or not isinstance(h.forward_stack, list):
                return {
                    "id": 3,
                    "name": name,
                    "passed": False,
                    "detail": f"Tab {tid} back_stack or forward_stack is not a list.",
                }
            if h.current_page is None and (len(h.back_stack) > 0 or len(h.forward_stack) > 0):
                return {
                    "id": 3,
                    "name": name,
                    "passed": False,
                    "detail": f"Tab {tid} has no current page but has non-empty history stacks.",
                }

        return {"id": 3, "name": name, "passed": True, "detail": "All tabs have valid back and forward stacks."}

    def _check_valid_page_entries(self, tab_manager: TabManager) -> dict:
        name = "Valid Page Entries"
        if not isinstance(tab_manager.tabs, dict):
            return {"id": 4, "name": name, "passed": False, "detail": "Tab collection is invalid."}

        for tid, tab in tab_manager.tabs.items():
            if not isinstance(tab, Tab) or not isinstance(tab.history, TabHistory):
                return {"id": 4, "name": name, "passed": False, "detail": f"Tab {tid} history is invalid."}
            h = tab.history
            if h.current_page is not None and not is_valid_url(h.current_page):
                return {
                    "id": 4,
                    "name": name,
                    "passed": False,
                    "detail": f"Tab {tid} has invalid current_page: {h.current_page!r}.",
                }
            for stack_name, stack in (("back_stack", h.back_stack), ("forward_stack", h.forward_stack)):
                if not isinstance(stack, list):
                    return {"id": 4, "name": name, "passed": False, "detail": f"Tab {tid} {stack_name} is not a list."}
                for entry in stack:
                    if not is_valid_url(entry):
                        return {
                            "id": 4,
                            "name": name,
                            "passed": False,
                            "detail": f"Tab {tid} {stack_name} contains invalid URL entry: {entry!r}.",
                        }

        return {"id": 4, "name": name, "passed": True, "detail": "All stored URL entries are valid."}

    def _check_independent_histories(self, tab_manager: TabManager) -> dict:
        name = "Independent Tab Histories"
        if not isinstance(tab_manager.tabs, dict):
            return {"id": 5, "name": name, "passed": False, "detail": "Tab collection is invalid."}

        history_ids: dict[int, int] = {}
        stack_ids: dict[int, str] = {}

        for tid, tab in tab_manager.tabs.items():
            if not isinstance(tab, Tab) or not isinstance(tab.history, TabHistory):
                return {"id": 5, "name": name, "passed": False, "detail": f"Tab {tid} history is invalid."}
            h = tab.history
            hid = id(h)
            if hid in history_ids:
                return {
                    "id": 5,
                    "name": name,
                    "passed": False,
                    "detail": f"Tab {tid} shares the same TabHistory object as Tab {history_ids[hid]}.",
                }
            history_ids[hid] = tid

            back_id = id(h.back_stack)
            fwd_id = id(h.forward_stack)
            if back_id == fwd_id:
                return {
                    "id": 5,
                    "name": name,
                    "passed": False,
                    "detail": f"Tab {tid} shares the same list object for back_stack and forward_stack.",
                }
            if back_id in stack_ids:
                return {
                    "id": 5,
                    "name": name,
                    "passed": False,
                    "detail": f"Tab {tid} back_stack aliases {stack_ids[back_id]}.",
                }
            stack_ids[back_id] = f"Tab {tid} back_stack"

            if fwd_id in stack_ids:
                return {
                    "id": 5,
                    "name": name,
                    "passed": False,
                    "detail": f"Tab {tid} forward_stack aliases {stack_ids[fwd_id]}.",
                }
            stack_ids[fwd_id] = f"Tab {tid} forward_stack"

        return {
            "id": 5,
            "name": name,
            "passed": True,
            "detail": "Every tab maintains independent history stacks.",
        }

    def _check_overall_browser_state(self, tab_manager: TabManager) -> dict:
        name = "Valid Browser Navigation State"
        if not isinstance(tab_manager.tabs, dict) or len(tab_manager.tabs) == 0:
            return {"id": 6, "name": name, "passed": False, "detail": "Browser must contain at least one open tab."}

        valid_ids = [k for k in tab_manager.tabs.keys() if isinstance(k, int) and not isinstance(k, bool)]
        if valid_ids and tab_manager._next_tab_id <= max(valid_ids):
            return {
                "id": 6,
                "name": name,
                "passed": False,
                "detail": "Next tab ID counter is not strictly greater than existing tab IDs.",
            }

        return {
            "id": 6,
            "name": name,
            "passed": True,
            "detail": "Browser state remains consistent after navigation operations.",
        }
