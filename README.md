# Browser History and Tab Cycle Engine

A beginner-friendly Data Structures and Algorithms (DSA) project that simulates browser navigation (Back, Forward, Visit) and multi-tab management, complete with sequential action logging, automated state consistency validation, a Flask REST API, and a responsive browser-style web interface.

> **Note:** This is an in-memory DSA simulation. It does **not** load external websites, use a database, or integrate third-party APIs.

---

## Project Overview

Web browsers rely on classic linear data structures to track where a user has been and where they can go next in every tab. This project models that behavior cleanly in Python using stacks, lists, and dictionaries, exposes every operation through a Flask API, and visualizes the live internal state (Back stack, Current page, Forward stack, Action Log, and Consistency Checker) in a clean browser interface.

---

## Project Structure

```text
TIMELINE-HOPPER-/
├── engine/
│   ├── __init__.py          # Marks engine as a Python package
│   ├── history.py           # TabHistory class (Back/Forward stacks + URL validation)
│   ├── tab_manager.py       # Tab and TabManager classes (tab dictionary + tab order list)
│   ├── logger.py            # ActionLogger class (sequential log of all user actions)
│   ├── validator.py         # ConsistencyChecker class (6 invariant checks)
│   └── browser_engine.py    # BrowserEngine facade integrating tabs, logging, and validation
├── templates/
│   └── index.html           # Browser-style frontend HTML layout
├── static/
│   ├── style.css            # Responsive minimal styling
│   └── app.js               # Frontend JavaScript connected to the Flask API
├── tests/
│   ├── __init__.py
│   ├── test_history.py          # Unit tests for Back/Forward/Visit history logic
│   ├── test_tab_manager.py      # Unit tests for multi-tab independence and switching
│   ├── test_logger_validator.py # Unit tests for action logging & consistency failure detection
│   ├── test_api.py              # Flask API endpoint tests
│   └── test_scenarios.py        # End-to-end Phase 6 verification scenarios
├── app.py                   # Flask server and REST API endpoints
├── requirements.txt         # Python package dependencies
└── README.md                # Project documentation
```

---

## Features

- **Independent Multi-Tab Browsing**: Open multiple tabs with unique IDs and switch between them without mixing histories.
- **Visit, Back, and Forward Navigation**: Classic two-stack browser history per tab with safe empty-stack handling and URL validation.
- **Forward History Clearing & Deleted Future Archive**: Visiting a new URL after going Back automatically clears the live `forward_stack` while archiving discarded branches for inspection in the **History & Deleted Future** tab.
- **Action Logging**: Records every `VISIT`, `BACK`, `FORWARD`, `OPEN_TAB`, and `SWITCH_TAB` action (both successes and failures) with sequential action numbers and descriptions.
- **Automated Consistency Checker**: Validates 6 browser invariants after every single operation and reports `PASS` or `FAIL` with clear explanations without silently mutating broken state (displayed at the bottom of the interface).
- **Responsive Browser UI**: Clean tab bar, navigation controls (with Back/Forward disabled when unavailable), placeholder viewport, tabbed **Current Browser History** / **History & Deleted Future** views, action log table, and bottom consistency panel.

---

## Technology Stack

- **Core Logic**: Python 3
- **Backend API**: Flask
- **Frontend**: HTML5, CSS3, Vanilla JavaScript (`fetch` API)
- **Testing**: `pytest`

---

## Data Structures Used

| Component | Python Data Structure | Role |
|---|---|---|
| Back History | `list` (used as a LIFO Stack) | Stores previously visited pages; `.append()` pushes and `.pop()` restores the most recent page in $O(1)$ time. |
| Forward History | `list` (used as a LIFO Stack) | Stores pages popped during Back navigation; `.append()` pushes, `.pop()` restores, and `.clear()` resets on a new visit. |
| Tab Collection | `dict[int, Tab]` | Maps each unique integer `tab_id` to its `Tab` object for $O(1)$ average-time lookup when switching tabs. |
| Tab Order | `list[int]` | Tracks the order in which tabs were opened for consistent display and cycling. |
| Action Log | `list[dict]` | Appends sequential action records in chronological order. |

---

## Explanation of Back and Forward Operations

Each tab maintains a `TabHistory` object with three fields:
- `back_stack` (LIFO stack)
- `current_page` (string or `None`)
- `forward_stack` (LIFO stack)

1. **VISIT (`url`)**:
   - Validate and normalize the URL (e.g., `google.com` becomes `https://google.com`).
   - If `current_page` is not `None`, push `current_page` onto `back_stack`.
   - Set `current_page` to the new URL.
   - Clear `forward_stack` (old forward branches are discarded when navigating to a new page).

2. **BACK**:
   - If `back_stack` is empty, do nothing and return a failure message.
   - Otherwise, push `current_page` onto `forward_stack`.
   - Pop the top URL from `back_stack` and set it as `current_page`.

3. **FORWARD**:
   - If `forward_stack` is empty, do nothing and return a failure message.
   - Otherwise, push `current_page` onto `back_stack`.
   - Pop the top URL from `forward_stack` and set it as `current_page`.

---

## Explanation of Tab Management

`TabManager` manages all open tabs using:
- `tabs`: a dictionary `{tab_id: Tab}` where each `Tab` owns its own `TabHistory` instance.
- `tab_order`: a list of tab IDs in creation order.
- `active_tab_id`: the ID of the currently focused tab (initialized with Tab `1`).

- **OPEN TAB**: Generates a strictly increasing unique integer `tab_id`, creates a new `Tab` with empty stacks, adds it to `tabs` and `tab_order`, and sets `active_tab_id` to the new tab.
- **SWITCH TAB (`tab_id`)**: Verifies that `tab_id` is a valid integer present in `tabs`. If valid, updates `active_tab_id`; otherwise, keeps the current active tab unchanged and returns an error.

---

## Explanation of Consistency Checking

After every operation (including failed operations), `ConsistencyChecker.validate()` checks 6 invariants:

1. **Unique Tab IDs**: Every tab has a unique positive integer ID matching its dictionary key and `tab_order`.
2. **Active Tab Exists**: `active_tab_id` is a valid integer key present in `tabs`.
3. **Valid Back & Forward Stacks**: Both stacks are Python lists, and if `current_page` is `None`, both stacks must be empty.
4. **Valid Page Entries**: Every stored URL in `current_page`, `back_stack`, and `forward_stack` passes URL validation.
5. **Independent Tab Histories**: Verified via Python object identity (`id()`) so no two tabs share the same `TabHistory` object or stack lists.
6. **Valid Browser Navigation State**: At least one tab is open and `_next_tab_id` exceeds all existing tab IDs.

It returns `PASS` when all 6 checks succeed, or `FAIL` with specific failure details when any invariant is violated.

---

## Installation and Running the Project

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Flask Application

```bash
python3 app.py
```

Open your browser and visit `http://127.0.0.1:5000`.

### 3. Run the Test Suite

```bash
python3 -m pytest -v
```

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/state` | Returns all open tabs, their histories, the active tab, and latest validation status. |
| `POST` | `/api/visit` | Visits `{"url": "..."}` in the active tab. |
| `POST` | `/api/back` | Navigates back in the active tab. |
| `POST` | `/api/forward` | Navigates forward in the active tab. |
| `POST` | `/api/reload` | Reloads the active tab's current page in place without altering stacks. |
| `POST` | `/api/tabs` | Opens a new tab and makes it active. |
| `POST` | `/api/tabs/switch` | Switches to `{"tab_id": <int>}`. |
| `GET` | `/api/logs` | Returns the complete sequential action log. |
| `GET` | `/api/history` | Returns chronological browsing history and deleted future branches (optional `?tab_id=<int>`). |
| `GET` | `/api/validate` | Runs and returns the consistency check report. |

---

## Example Test Scenarios

1. **Standard Back & Forward**: Visit `https://google.com`, `https://youtube.com`, and `https://github.com`. Press **Back** twice to return to Google, then press **Forward** to return to YouTube.
2. **Forward Stack Reset**: From YouTube (with GitHub in the forward stack), go **Back** to Google and visit `https://instagram.com`. Confirm that `forward_stack` becomes empty.
3. **Independent Multi-Tab History**: Open Tab 2 with `+`, visit `https://wikipedia.org` and `https://python.org`, then switch back to Tab 1 to confirm Tab 1 is still on `https://instagram.com`.
4. **Boundary & Error Handling**: Try pressing **Back** or **Forward** on a fresh tab, submit an invalid URL like `not a url`, or send an invalid tab ID to `/api/tabs/switch`. Verify descriptive error messages appear, actions are logged as `FAILURE`, and consistency status remains `PASS`.
