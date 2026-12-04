"""Tests for ActionLogger, ConsistencyChecker, and BrowserEngine integration."""

from engine.browser_engine import BrowserEngine
from engine.tab_manager import Tab


def test_action_logger_records_success_and_failure_actions():
    engine = BrowserEngine()

    engine.visit("https://google.com")
    engine.visit("https://youtube.com")
    engine.back()
    engine.forward()
    engine.forward()  # Failure: empty forward stack
    engine.open_tab()
    engine.switch_tab(1)
    engine.switch_tab(999)  # Failure: nonexistent tab
    engine.visit("bad url")  # Failure: invalid URL

    logs = engine.get_logs()
    assert len(logs) == 9
    assert [entry["action_number"] for entry in logs] == list(range(1, 10))

    assert logs[0]["action_type"] == "VISIT"
    assert logs[0]["result"] == "SUCCESS"
    assert logs[0]["url"] == "https://google.com"
    assert logs[0]["tab_id"] == 1

    assert logs[4]["action_type"] == "FORWARD"
    assert logs[4]["result"] == "FAILURE"

    assert logs[5]["action_type"] == "OPEN_TAB"
    assert logs[5]["result"] == "SUCCESS"
    assert logs[5]["tab_id"] == 2

    assert logs[6]["action_type"] == "SWITCH_TAB"
    assert logs[6]["result"] == "SUCCESS"
    assert logs[6]["tab_id"] == 1

    assert logs[7]["action_type"] == "SWITCH_TAB"
    assert logs[7]["result"] == "FAILURE"

    assert logs[8]["action_type"] == "VISIT"
    assert logs[8]["result"] == "FAILURE"


def test_validation_runs_after_every_action_and_passes():
    engine = BrowserEngine()
    assert engine.get_latest_validation()["status"] == "PASS"

    for result in [
        engine.visit("google.com"),
        engine.visit("youtube.com"),
        engine.back(),
        engine.back(),  # unsuccessful back
        engine.forward(),
        engine.open_tab(),
        engine.switch_tab(999),  # unsuccessful switch
        engine.switch_tab(1),
    ]:
        assert result["validation"]["status"] == "PASS"
        assert result["validation"]["passed"] is True
        assert len(result["validation"]["checks"]) == 6
        assert result["validation"]["checked_at_action"] == result["action"]["action_number"]


def test_consistency_checker_detects_missing_active_tab():
    engine = BrowserEngine()
    engine.tab_manager.active_tab_id = 404

    report = engine.validate_now()
    assert report["status"] == "FAIL"
    assert report["passed"] is False
    assert any("Active Tab Exists" in failure for failure in report["failures"])
    # Must not silently fix broken active_tab_id
    assert engine.tab_manager.active_tab_id == 404


def test_consistency_checker_detects_invalid_page_entry():
    engine = BrowserEngine()
    engine.visit("https://google.com")
    engine.tab_manager.tabs[1].history.back_stack.append("not a valid url")

    report = engine.validate_now()
    assert report["status"] == "FAIL"
    assert any("Valid Page Entries" in failure for failure in report["failures"])


def test_consistency_checker_detects_non_empty_stacks_with_no_current_page():
    engine = BrowserEngine()
    engine.tab_manager.tabs[1].history.back_stack.append("https://google.com")

    report = engine.validate_now()
    assert report["status"] == "FAIL"
    assert any("Valid Back & Forward Stacks" in failure for failure in report["failures"])


def test_consistency_checker_detects_shared_history_reference():
    engine = BrowserEngine()
    engine.open_tab()
    # Deliberately alias Tab 2's history to Tab 1's history
    engine.tab_manager.tabs[2].history = engine.tab_manager.tabs[1].history

    report = engine.validate_now()
    assert report["status"] == "FAIL"
    assert any("Independent Tab Histories" in failure for failure in report["failures"])


def test_consistency_checker_detects_duplicate_or_mismatched_tab_id():
    engine = BrowserEngine()
    engine.open_tab()
    bad_tab = Tab(1)  # ID collides with Tab 1 under key 2
    engine.tab_manager.tabs[2] = bad_tab

    report = engine.validate_now()
    assert report["status"] == "FAIL"
    assert any("Unique Tab IDs" in failure for failure in report["failures"])
