"""API endpoint and end-to-end scenario tests for the Flask backend."""

import pytest

from app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_initial_state_and_validate_endpoints(client):
    state_resp = client.get("/api/state")
    assert state_resp.status_code == 200
    state_data = state_resp.get_json()
    assert state_data["active_tab_id"] == 1
    assert state_data["tab_count"] == 1
    assert state_data["tabs"][0]["current_page"] is None
    assert state_data["validation"]["status"] == "PASS"

    val_resp = client.get("/api/validate")
    assert val_resp.status_code == 200
    assert val_resp.get_json()["status"] == "PASS"


def test_navigation_endpoints_full_scenario(client):
    # 1. Visit Google, YouTube, GitHub
    for url in ["https://google.com", "https://youtube.com", "https://github.com"]:
        resp = client.post("/api/visit", json={"url": url})
        assert resp.status_code == 200
        assert resp.get_json()["success"] is True

    # 2. Press Back once and twice
    back1 = client.post("/api/back")
    assert back1.status_code == 200
    assert back1.get_json()["state"]["active_tab"]["current_page"] == "https://youtube.com"

    back2 = client.post("/api/back")
    assert back2.status_code == 200
    assert back2.get_json()["state"]["active_tab"]["current_page"] == "https://google.com"

    # 3. Press Forward
    fwd1 = client.post("/api/forward")
    assert fwd1.status_code == 200
    assert fwd1.get_json()["state"]["active_tab"]["current_page"] == "https://youtube.com"
    assert fwd1.get_json()["state"]["active_tab"]["forward_stack"] == ["https://github.com"]

    # 4 & 5. Visit Instagram after Back/Forward state -> clears old forward history
    visit_ig = client.post("/api/visit", json={"url": "https://instagram.com"})
    assert visit_ig.status_code == 200
    active = visit_ig.get_json()["state"]["active_tab"]
    assert active["current_page"] == "https://instagram.com"
    assert active["back_stack"] == ["https://google.com", "https://youtube.com"]
    assert active["forward_stack"] == []


def test_multi_tab_workflow_via_api(client):
    client.post("/api/visit", json={"url": "https://google.com"})

    open_resp = client.post("/api/tabs")
    assert open_resp.status_code == 201
    open_data = open_resp.get_json()
    assert open_data["state"]["active_tab_id"] == 2
    assert open_data["state"]["tab_count"] == 2

    client.post("/api/visit", json={"url": "https://github.com"})

    open_resp_3 = client.post("/api/tabs")
    assert open_resp_3.status_code == 201
    assert open_resp_3.get_json()["state"]["active_tab_id"] == 3
    client.post("/api/visit", json={"url": "https://youtube.com"})

    # Switch back to Tab 1 and verify independent histories
    sw1 = client.post("/api/tabs/switch", json={"tab_id": 1})
    assert sw1.status_code == 200
    assert sw1.get_json()["state"]["active_tab"]["current_page"] == "https://google.com"

    sw2 = client.post("/api/tabs/switch", json={"tab_id": 2})
    assert sw2.status_code == 200
    assert sw2.get_json()["state"]["active_tab"]["current_page"] == "https://github.com"


def test_empty_stacks_and_invalid_inputs_via_api(client):
    # Empty back / forward
    resp_back = client.post("/api/back")
    assert resp_back.status_code == 400
    assert resp_back.get_json()["success"] is False

    resp_fwd = client.post("/api/forward")
    assert resp_fwd.status_code == 400
    assert resp_fwd.get_json()["success"] is False

    # Invalid URLs
    for bad_payload in [{"url": ""}, {"url": "invalid url"}, {}, {"url": 123}]:
        resp = client.post("/api/visit", json=bad_payload)
        assert resp.status_code == 400
        assert resp.get_json()["success"] is False

    # Invalid JSON / non-dict body
    resp_raw = client.post("/api/visit", data="not-json", content_type="application/json")
    assert resp_raw.status_code == 400
    assert resp_raw.get_json()["success"] is False

    resp_arr = client.post("/api/tabs/switch", json=[1, 2])
    assert resp_arr.status_code == 400
    assert resp_arr.get_json()["success"] is False

    # Invalid tab IDs
    for bad_tab in [999, "1", True, None, -5]:
        resp_sw = client.post("/api/tabs/switch", json={"tab_id": bad_tab})
        assert resp_sw.status_code == 400
        assert resp_sw.get_json()["success"] is False

    # Unknown API route & wrong HTTP method
    assert client.get("/api/unknown").status_code == 404
    assert client.get("/api/visit").status_code == 405

    # Verify logs captured actions and validation remains PASS
    logs_resp = client.get("/api/logs")
    assert logs_resp.status_code == 200
    assert logs_resp.get_json()["count"] >= 10
    assert client.get("/api/validate").get_json()["status"] == "PASS"


def test_history_endpoint_tracks_deleted_future_branches(client):
    first_visit = client.post("/api/visit", json={"url": "https://google.com"}).get_json()
    assert first_visit["deleted_future_event"] is None

    client.post("/api/visit", json={"url": "https://youtube.com"})
    client.post("/api/visit", json={"url": "https://github.com"})
    client.post("/api/back")
    client.post("/api/back")
    # Now on google.com with forward_stack = [github.com, youtube.com]
    branch_visit = client.post("/api/visit", json={"url": "https://instagram.com"}).get_json()
    assert branch_visit["deleted_future_event"] is not None
    assert branch_visit["deleted_future_event"]["discarded_pages"] == [
        "https://youtube.com",
        "https://github.com",
    ]

    hist_resp = client.get("/api/history")
    assert hist_resp.status_code == 200
    hist_data = hist_resp.get_json()

    assert hist_data["deleted_future_count"] == 2
    assert len(hist_data["deleted_future"]) == 1
    branch = hist_data["deleted_future"][0]
    assert branch["tab_id"] == 1
    assert branch["from_page"] == "https://google.com"
    assert branch["replaced_by"] == "https://instagram.com"
    assert branch["discarded_pages"] == ["https://youtube.com", "https://github.com"]

    deleted_events = [e for e in hist_data["entries"] if e["event_type"] == "DELETED_FUTURE"]
    assert [e["url"] for e in deleted_events] == ["https://youtube.com", "https://github.com"]

    # Invalid tab_id query param returns 400
    bad_hist = client.get("/api/history?tab_id=abc")
    assert bad_hist.status_code == 400
    # Filtering by valid tab_id works
    tab2_hist = client.get("/api/history?tab_id=2")
    assert tab2_hist.status_code == 200
    assert tab2_hist.get_json()["total_entries"] == 0


def test_reload_endpoint_preserves_stacks_and_logs(client):
    # Reload on empty tab fails cleanly
    empty_reload = client.post("/api/reload")
    assert empty_reload.status_code == 400
    assert empty_reload.get_json()["success"] is False

    client.post("/api/visit", json={"url": "https://google.com"})
    client.post("/api/visit", json={"url": "https://youtube.com"})
    client.post("/api/visit", json={"url": "https://github.com"})
    client.post("/api/back")

    reload_resp = client.post("/api/reload")
    assert reload_resp.status_code == 200
    data = reload_resp.get_json()
    assert data["success"] is True
    assert data["action"]["action_type"] == "RELOAD"
    assert data["validation"]["status"] == "PASS"

    active = data["state"]["active_tab"]
    assert active["tab_id"] == 1
    assert data["state"]["tab_count"] == 1
    assert active["current_page"] == "https://youtube.com"
    assert active["back_stack"] == ["https://google.com"]
    assert active["forward_stack"] == ["https://github.com"]
    assert active["can_reload"] is True


def test_stateless_serverless_snapshots_preserve_back_stack_across_instances():
    # Each separate create_app() represents a different Vercel serverless container
    c1 = create_app().test_client()
    c2 = create_app().test_client()
    c3 = create_app().test_client()
    c4 = create_app().test_client()
    c5 = create_app().test_client()

    init_snap = c1.get("/api/state").get_json()["snapshot"]

    r1 = c1.post("/api/visit", json={"url": "whatsapp.com", "snapshot": init_snap}).get_json()
    assert r1["state"]["active_tab"]["current_page"] == "https://whatsapp.com"

    r2 = c2.post("/api/visit", json={"url": "instagram.com", "snapshot": r1["snapshot"]}).get_json()
    assert r2["state"]["active_tab"]["back_stack"] == ["https://whatsapp.com"]

    r3 = c3.post("/api/visit", json={"url": "reddit.com", "snapshot": r2["snapshot"]}).get_json()
    assert r3["state"]["active_tab"]["current_page"] == "https://reddit.com"
    assert r3["state"]["active_tab"]["back_stack"] == ["https://whatsapp.com", "https://instagram.com"]
    assert len(r3["logs"]) == 3

    # Back, Forward, Sync, and POST /api/validate on fresh containers
    r4 = c4.post("/api/back", json={"snapshot": r3["snapshot"]}).get_json()
    assert r4["state"]["active_tab"]["current_page"] == "https://instagram.com"
    assert r4["state"]["active_tab"]["forward_stack"] == ["https://reddit.com"]

    r5 = c5.post("/api/validate", json={"snapshot": r4["snapshot"]}).get_json()
    assert r5["status"] == "PASS"
    assert r5["checked_at_action"] == 4

    sync_resp = c5.post("/api/sync", json={"snapshot": r4["snapshot"]})
    assert sync_resp.status_code == 200
    assert sync_resp.get_json()["state"]["active_tab"]["current_page"] == "https://instagram.com"

    bad_snap = c5.post("/api/visit", json={"url": "google.com", "snapshot": {"tabs": []}})
    assert bad_snap.status_code == 400
    assert bad_snap.get_json()["success"] is False
