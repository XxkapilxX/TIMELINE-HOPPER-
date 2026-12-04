"""Tab management logic using a dictionary of independent Tab objects and a tab order list."""

from engine.history import TabHistory


class Tab:
    """Represents a single browser tab with a unique ID and independent history."""

    def __init__(self, tab_id: int) -> None:
        self.tab_id: int = tab_id
        self.history: TabHistory = TabHistory()

    def to_dict(self, is_active: bool = False) -> dict:
        """Serialize tab state to a JSON-friendly dictionary."""
        history_data = self.history.to_dict()
        return {
            "tab_id": self.tab_id,
            "is_active": is_active,
            "back_stack": history_data["back_stack"],
            "current_page": history_data["current_page"],
            "forward_stack": history_data["forward_stack"],
            "deleted_future": history_data["deleted_future"],
            "can_go_back": history_data["can_go_back"],
            "can_go_forward": history_data["can_go_forward"],
            "can_reload": history_data["can_reload"],
        }


class TabManager:
    """Manages multiple independent browser tabs and delegates navigation to the active tab."""

    def __init__(self) -> None:
        # Dictionary mapping unique tab_id -> Tab instance
        self.tabs: dict[int, Tab] = {}
        # List tracking open tab IDs in order
        self.tab_order: list[int] = []
        self._next_tab_id: int = 1
        self.active_tab_id: int = 0

        # Initialize the browser with Tab 1 active
        self.open_tab()

    def open_tab(self) -> tuple[bool, str, int]:
        """Create a new independent tab with a unique ID and make it active."""
        tab_id = self._next_tab_id
        self._next_tab_id += 1

        new_tab = Tab(tab_id)
        self.tabs[tab_id] = new_tab
        self.tab_order.append(tab_id)
        self.active_tab_id = tab_id

        return True, f"Opened Tab {tab_id} and set it as active.", tab_id

    def switch_tab(self, tab_id: object) -> tuple[bool, str, int | None]:
        """Switch to an existing tab by its tab ID."""
        if isinstance(tab_id, bool) or not isinstance(tab_id, int):
            return False, f"Invalid tab ID: '{tab_id}'. Tab ID must be an integer.", None

        if tab_id not in self.tabs:
            return False, f"Tab {tab_id} does not exist.", None

        self.active_tab_id = tab_id
        return True, f"Switched to Tab {tab_id}.", tab_id

    def get_active_tab(self) -> Tab:
        """Return the currently active Tab object."""
        return self.tabs[self.active_tab_id]

    def visit(self, url: object) -> tuple[bool, str, str | None]:
        """Visit a URL in the currently active tab."""
        active_tab = self.get_active_tab()
        return active_tab.history.visit(url)

    def back(self) -> tuple[bool, str, str | None]:
        """Perform Back navigation in the currently active tab."""
        active_tab = self.get_active_tab()
        return active_tab.history.back()

    def forward(self) -> tuple[bool, str, str | None]:
        """Perform Forward navigation in the currently active tab."""
        active_tab = self.get_active_tab()
        return active_tab.history.forward()

    def reload(self) -> tuple[bool, str, str | None]:
        """Reload the current page in the currently active tab."""
        active_tab = self.get_active_tab()
        return active_tab.history.reload()

    def get_state(self) -> dict:
        """Return full browser state including all tabs and active tab details."""
        tabs_list = [
            self.tabs[tid].to_dict(is_active=(tid == self.active_tab_id))
            for tid in self.tab_order
            if tid in self.tabs
        ]
        active_tab = self.tabs.get(self.active_tab_id)
        return {
            "active_tab_id": self.active_tab_id,
            "tab_count": len(self.tabs),
            "tabs": tabs_list,
            "active_tab": active_tab.to_dict(is_active=True) if active_tab else None,
        }
