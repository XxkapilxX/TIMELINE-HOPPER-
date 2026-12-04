"""Unit tests for core TabHistory navigation operations."""

from engine.history import TabHistory


def test_initial_history_state():
    history = TabHistory()
    assert history.current_page is None
    assert history.back_stack == []
    assert history.forward_stack == []
    assert history.can_go_back() is False
    assert history.can_go_forward() is False


def test_visit_sequence_updates_back_stack():
    history = TabHistory()

    ok1, _, url1 = history.visit("google.com")
    assert ok1 is True
    assert url1 == "https://google.com"
    assert history.current_page == "https://google.com"
    assert history.back_stack == []

    ok2, _, url2 = history.visit("youtube.com")
    assert ok2 is True
    assert url2 == "https://youtube.com"
    assert history.current_page == "https://youtube.com"
    assert history.back_stack == ["https://google.com"]

    ok3, _, _ = history.visit("https://github.com")
    assert ok3 is True
    assert history.current_page == "https://github.com"
    assert history.back_stack == ["https://google.com", "https://youtube.com"]
    assert history.forward_stack == []


def test_back_and_forward_navigation():
    history = TabHistory()
    history.visit("https://google.com")
    history.visit("https://youtube.com")
    history.visit("https://github.com")

    ok_back1, _, page = history.back()
    assert ok_back1 is True
    assert page == "https://youtube.com"
    assert history.back_stack == ["https://google.com"]
    assert history.forward_stack == ["https://github.com"]

    ok_back2, _, page = history.back()
    assert ok_back2 is True
    assert page == "https://google.com"
    assert history.back_stack == []
    assert history.forward_stack == ["https://github.com", "https://youtube.com"]

    ok_fwd, _, page = history.forward()
    assert ok_fwd is True
    assert page == "https://youtube.com"
    assert history.back_stack == ["https://google.com"]
    assert history.forward_stack == ["https://github.com"]


def test_visit_after_back_clears_forward_stack():
    history = TabHistory()
    history.visit("https://google.com")
    history.visit("https://youtube.com")
    history.visit("https://github.com")

    history.back()
    assert history.forward_stack == ["https://github.com"]

    history.visit("https://instagram.com")
    assert history.current_page == "https://instagram.com"
    assert history.back_stack == ["https://google.com", "https://youtube.com"]
    assert history.forward_stack == []


def test_empty_back_and_forward_stacks_handled_safely():
    history = TabHistory()

    ok_back, msg_back, page_back = history.back()
    assert ok_back is False
    assert "No previous page" in msg_back
    assert page_back is None

    ok_fwd, msg_fwd, page_fwd = history.forward()
    assert ok_fwd is False
    assert "No forward page" in msg_fwd
    assert page_fwd is None


def test_invalid_urls_rejected_without_corrupting_state():
    history = TabHistory()
    history.visit("https://google.com")

    for bad_url in ["", "   ", "not a url", "invalid", "http://", "ftp://example.com", "javascript:alert(1)", None, 123]:
        ok, msg, _ = history.visit(bad_url)
        assert ok is False
        assert msg
        assert history.current_page == "https://google.com"
        assert history.back_stack == []
        assert history.forward_stack == []


def test_reload_preserves_back_and_forward_stacks():
    history = TabHistory()
    ok_empty, msg_empty, page_empty = history.reload()
    assert ok_empty is False
    assert "No page" in msg_empty
    assert page_empty is None
    assert history.can_reload() is False

    history.visit("https://google.com")
    history.visit("https://youtube.com")
    history.visit("https://github.com")
    history.back()  # current=youtube, back=[google], forward=[github]

    assert history.can_reload() is True
    ok_reload, msg_reload, page_reload = history.reload()
    assert ok_reload is True
    assert page_reload == "https://youtube.com"
    assert "Reloaded" in msg_reload
    assert history.back_stack == ["https://google.com"]
    assert history.forward_stack == ["https://github.com"]
