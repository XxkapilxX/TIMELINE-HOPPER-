"""Comprehensive Phase 6 scenario tests verifying all 14 requirements and frontend serving."""

import pytest

from app import create_app


@pytest.fixture()
def client():
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_frontend_and_static_assets_served(client):
    home = client.get("/")
    assert home.status_code == 200
    html = home.get_data(as_text=True)
    assert "Browser History &amp; Tab Cycle Engine" in html
    assert "back-btn" in html
    assert "forward-btn" in html
    assert "new-tab-btn" in html
    assert "tab-current-history-btn" in html
    assert "tab-full-history-btn" in html
    assert "deleted-future-container" in html

    css = client.get("/static/style.css")
    assert css.status_code == 200

    js = client.get("/static/app.js")
    assert js.status_code == 200


def test_complete_phase_6_scenarios(client):
    expected_actions = 0

    def assert_valid_after_action(resp_json, expected_action_num):
        assert resp_json["action"]["action_number"] == expected_action_num
        assert resp_json["validation"]["status"] == "PASS"
        assert resp_json["validation"]["checked_at_action"] == expected_action_num
        state = resp_json["state"]
        tab_ids = [t["tab_id"] for t in state["tabs"]]
        assert state["active_tab_id"] in tab_ids

    # 1. Visit Google, YouTube and GitHub
    for url in ["https://google.com", "https://youtube.com", "https://github.com"]:
        r = client.post("/api/visit", json={"url": url})
        assert r.status_code == 200
        expected_actions += 1
        assert_valid_after_action(r.get_json(), expected_actions)

    # 2. Press Back once and twice
    r = client.post("/api/back")
    assert r.status_code == 200
    expected_actions += 1
    data = r.get_json()
    assert data["state"]["active_tab"]["current_page"] == "https://youtube.com"
    assert_valid_after_action(data, expected_actions)

    r = client.post("/api/back")
    assert r.status_code == 200
    expected_actions += 1
    data = r.get_json()
    assert data["state"]["active_tab"]["current_page"] == "https://google.com"
    assert_valid_after_action(data, expected_actions)

    # 3. Press Forward
    r = client.post("/api/forward")
    assert r.status_code == 200
    expected_actions += 1
    data = r.get_json()
    assert data["state"]["active_tab"]["current_page"] == "https://youtube.com"
    assert_valid_after_action(data, expected_actions)

    # 4 & 5. Go Back and visit Instagram; confirm old forward history is cleared
    r = client.post("/api/back")
    assert r.status_code == 200
    expected_actions += 1
    data = r.get_json()
    assert data["state"]["active_tab"]["current_page"] == "https://google.com"
    assert data["state"]["active_tab"]["forward_stack"] == ["https://github.com", "https://youtube.com"]
    assert_valid_after_action(data, expected_actions)

    r = client.post("/api/visit", json={"url": "https://instagram.com"})
    assert r.status_code == 200
    expected_actions += 1
    data = r.get_json()
    assert data["state"]["active_tab"]["current_page"] == "https://instagram.com"
    assert data["state"]["active_tab"]["back_stack"] == ["https://google.com"]
    assert data["state"]["active_tab"]["forward_stack"] == []
    assert_valid_after_action(data, expected_actions)

    # 6 & 7. Open multiple tabs and visit different URLs in different tabs
    r = client.post("/api/tabs")
    assert r.status_code == 201
    expected_actions += 1
    assert r.get_json()["state"]["active_tab_id"] == 2
    assert_valid_after_action(r.get_json(), expected_actions)

    # 9 & 10. Try Back & Forward on fresh Tab 2 when stacks are empty
    r = client.post("/api/back")
    assert r.status_code == 400
    expected_actions += 1
    assert r.get_json()["success"] is False
    assert_valid_after_action(r.get_json(), expected_actions)

    r = client.post("/api/forward")
    assert r.status_code == 400
    expected_actions += 1
    assert r.get_json()["success"] is False
    assert_valid_after_action(r.get_json(), expected_actions)

    for url in ["https://wikipedia.org", "https://python.org"]:
        r = client.post("/api/visit", json={"url": url})
        assert r.status_code == 200
        expected_actions += 1
        assert_valid_after_action(r.get_json(), expected_actions)

    r = client.post("/api/tabs")
    assert r.status_code == 201
    expected_actions += 1
    assert r.get_json()["state"]["active_tab_id"] == 3
    assert_valid_after_action(r.get_json(), expected_actions)

    r = client.post("/api/visit", json={"url": "https://flask.palletsprojects.com"})
    assert r.status_code == 200
    expected_actions += 1
    assert_valid_after_action(r.get_json(), expected_actions)

    # 8. Switch between tabs and verify histories remain independent
    r = client.post("/api/tabs/switch", json={"tab_id": 1})
    assert r.status_code == 200
    expected_actions += 1
    data = r.get_json()
    assert data["state"]["active_tab"]["current_page"] == "https://instagram.com"
    assert data["state"]["active_tab"]["back_stack"] == ["https://google.com"]
    assert_valid_after_action(data, expected_actions)

    r = client.post("/api/tabs/switch", json={"tab_id": 2})
    assert r.status_code == 200
    expected_actions += 1
    data = r.get_json()
    assert data["state"]["active_tab"]["current_page"] == "https://python.org"
    assert data["state"]["active_tab"]["back_stack"] == ["https://wikipedia.org"]
    assert_valid_after_action(data, expected_actions)

    # 14. Test invalid URLs, invalid tab IDs, and invalid API requests
    r = client.post("/api/visit", json={"url": "not a url"})
    assert r.status_code == 400
    expected_actions += 1
    assert_valid_after_action(r.get_json(), expected_actions)

    r = client.post("/api/tabs/switch", json={"tab_id": 999})
    assert r.status_code == 400
    expected_actions += 1
    assert_valid_after_action(r.get_json(), expected_actions)

    r = client.post("/api/visit", data="{bad json", content_type="application/json")
    assert r.status_code == 400
    assert r.get_json()["validation"]["status"] == "PASS"

    # 11, 12, 13. Verify every action appears in log, validation passes, and active tab exists
    logs_data = client.get("/api/logs").get_json()
    assert logs_data["count"] == expected_actions
    assert [entry["action_number"] for entry in logs_data["logs"]] == list(range(1, expected_actions + 1))

    state_data = client.get("/api/state").get_json()
    assert state_data["tab_count"] == 3
    assert state_data["active_tab_id"] in [t["tab_id"] for t in state_data["tabs"]]
    assert state_data["validation"]["status"] == "PASS"
