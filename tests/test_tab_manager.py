"""Unit tests for TabManager operations and tab independence."""

from engine.tab_manager import TabManager


def test_initial_tab_created_and_active():
    manager = TabManager()
    assert manager.active_tab_id == 1
    assert list(manager.tabs.keys()) == [1]
    assert manager.get_active_tab().tab_id == 1


def test_open_tab_assigns_unique_id_and_activates():
    manager = TabManager()
    ok, _, tab_id_2 = manager.open_tab()
    assert ok is True
    assert tab_id_2 == 2
    assert manager.active_tab_id == 2

    ok, _, tab_id_3 = manager.open_tab()
    assert ok is True
    assert tab_id_3 == 3
    assert manager.active_tab_id == 3
    assert len(manager.tabs) == 3


def test_independent_tab_histories():
    manager = TabManager()
    manager.visit("https://google.com")
    manager.visit("https://youtube.com")

    manager.open_tab()
    assert manager.active_tab_id == 2
    assert manager.get_active_tab().history.current_page is None
    manager.visit("https://github.com")
    manager.visit("https://instagram.com")

    # Switch back to Tab 1 and verify history is untouched
    ok, _, switched = manager.switch_tab(1)
    assert ok is True
    assert switched == 1
    tab1 = manager.get_active_tab()
    assert tab1.history.current_page == "https://youtube.com"
    assert tab1.history.back_stack == ["https://google.com"]

    # Switch to Tab 2 and verify its history is untouched
    manager.switch_tab(2)
    tab2 = manager.get_active_tab()
    assert tab2.history.current_page == "https://instagram.com"
    assert tab2.history.back_stack == ["https://github.com"]


def test_switch_to_nonexistent_or_invalid_tab_fails():
    manager = TabManager()
    for bad_id in [99, 0, -1, "1", True, None]:
        ok, msg, target = manager.switch_tab(bad_id)
        assert ok is False
        assert target is None
        assert msg
        assert manager.active_tab_id == 1
