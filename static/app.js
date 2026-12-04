"use strict";

(function () {
  const THEME_STORAGE_KEY = "bh_theme_preference";
  const THEMES = [
    { id: "retro", label: "Retro" },
    { id: "paper", label: "Paper" },
    { id: "matcha", label: "Matcha" },
    { id: "sakura", label: "Sakura" },
    { id: "skyline", label: "Skyline" },
    { id: "apricot", label: "Apricot" },
    { id: "lavender", label: "Lavender" },
  ];
  const THEME_IDS = THEMES.map((t) => t.id);

  const browserWindow = document.getElementById("browser-window");
  const browserClosedBar = document.getElementById("browser-closed-bar");
  const winCloseBtn = document.getElementById("win-close-btn");
  const winMinimizeBtn = document.getElementById("win-minimize-btn");
  const winFullscreenBtn = document.getElementById("win-fullscreen-btn");
  const winReopenBtn = document.getElementById("win-reopen-btn");

  const tabListEl = document.getElementById("tab-list");
  const newTabBtn = document.getElementById("new-tab-btn");
  const backBtn = document.getElementById("back-btn");
  const forwardBtn = document.getElementById("forward-btn");
  const reloadBtn = document.getElementById("reload-btn");
  const visitForm = document.getElementById("visit-form");
  const urlInput = document.getElementById("url-input");
  const statusBanner = document.getElementById("status-banner");
  const toastContainer = document.getElementById("toast-container");
  const currentPageArea = document.getElementById("current-page-area");
  const historyContainer = document.getElementById("history-container");
  const activeTabBadge = document.getElementById("active-tab-badge");

  const themeSwatchesEl = document.getElementById("theme-swatches");
  const themeSwatchBtns = Array.from(document.querySelectorAll(".theme-swatch"));
  const themeAutoBtn = document.getElementById("theme-auto-btn");
  const themeRandomBtn = document.getElementById("theme-random-btn");
  const themeActiveLabel = document.getElementById("theme-active-label");

  const tabCurrentHistoryBtn = document.getElementById("tab-current-history-btn");
  const tabFullHistoryBtn = document.getElementById("tab-full-history-btn");
  const currentHistoryView = document.getElementById("current-history-view");
  const fullHistoryView = document.getElementById("full-history-view");
  const deletedFutureCountBadge = document.getElementById("deleted-future-count-badge");
  const scopeAllBtn = document.getElementById("scope-all-btn");
  const scopeActiveBtn = document.getElementById("scope-active-btn");
  const deletedBranchesBadge = document.getElementById("deleted-branches-badge");
  const deletedFutureContainer = document.getElementById("deleted-future-container");
  const timelineCountBadge = document.getElementById("timeline-count-badge");
  const fullHistoryTimeline = document.getElementById("full-history-timeline");

  const logContainer = document.getElementById("log-container");
  const logCountBadge = document.getElementById("log-count-badge");
  const headerPill = document.getElementById("header-consistency-pill");
  const headerStatusEl = document.getElementById("header-validation-status");
  const validationBadge = document.getElementById("validation-badge");
  const validationSummary = document.getElementById("validation-summary");
  const validationChecksList = document.getElementById("validation-checks-list");
  const toggleDetailsBtn = document.getElementById("toggle-details-btn");
  const recheckBtn = document.getElementById("recheck-btn");

  const SNAPSHOT_STORAGE_KEY = "bh_engine_snapshot";
  let showValidationDetails = true;
  let historyScope = "all";
  let currentActiveTabId = null;
  let engineSnapshot = null;
  let latestHistoryData = { entries: [], deleted_future: [], deleted_future_count: 0, total_entries: 0 };

  function saveSnapshot(snapshot) {
    if (!snapshot || typeof snapshot !== "object") return;
    engineSnapshot = snapshot;
    try {
      sessionStorage.setItem(SNAPSHOT_STORAGE_KEY, JSON.stringify(snapshot));
    } catch (_err) {}
  }

  function loadSavedSnapshot() {
    try {
      const raw = sessionStorage.getItem(SNAPSHOT_STORAGE_KEY);
      if (!raw) return null;
      const parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : null;
    } catch (_err) {
      return null;
    }
  }

  const systemColorQuery = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;

  function getSavedThemePreference() {
    try {
      const stored = localStorage.getItem(THEME_STORAGE_KEY);
      if (stored === "auto" || THEME_IDS.includes(stored)) {
        return stored;
      }
    } catch (_err) {}
    const attrPref = document.documentElement.getAttribute("data-theme-preference");
    return attrPref === "auto" || THEME_IDS.includes(attrPref) ? attrPref : "retro";
  }

  function resolveTheme(preference) {
    if (preference === "auto") {
      return systemColorQuery && systemColorQuery.matches ? "charcoal" : "retro";
    }
    return THEME_IDS.includes(preference) ? preference : "retro";
  }

  function getThemeLabel(themeId) {
    if (themeId === "charcoal") return "Charcoal";
    const found = THEMES.find((t) => t.id === themeId);
    return found ? found.label : themeId;
  }

  function applyTheme(preference, persist = true) {
    const resolved = resolveTheme(preference);
    document.documentElement.setAttribute("data-theme", resolved);
    document.documentElement.setAttribute("data-theme-preference", preference);

    if (persist) {
      try {
        localStorage.setItem(THEME_STORAGE_KEY, preference);
      } catch (_err) {}
    }

    themeSwatchBtns.forEach((btn) => {
      const choice = btn.getAttribute("data-theme-choice");
      const isSelected = preference !== "auto" && choice === resolved;
      btn.classList.toggle("is-selected", isSelected);
      btn.setAttribute("aria-checked", isSelected ? "true" : "false");
    });

    if (themeAutoBtn) {
      const isAuto = preference === "auto";
      themeAutoBtn.classList.toggle("is-active", isAuto);
      themeAutoBtn.setAttribute("aria-pressed", isAuto ? "true" : "false");
    }

    if (themeActiveLabel) {
      themeActiveLabel.textContent =
        preference === "auto" ? `Auto (${getThemeLabel(resolved)})` : getThemeLabel(resolved);
    }
  }

  function cycleNextTheme() {
    const currentResolved = resolveTheme(getSavedThemePreference());
    const idx = THEME_IDS.indexOf(currentResolved);
    const nextId = THEME_IDS[(idx + 1) % THEME_IDS.length];
    applyTheme(nextId, true);
  }

  function pickRandomTheme() {
    const currentResolved = resolveTheme(getSavedThemePreference());
    const candidates = THEME_IDS.filter((id) => id !== currentResolved);
    const chosen = candidates[Math.floor(Math.random() * candidates.length)];
    applyTheme(chosen, true);
  }

  function initThemeSwitcher() {
    applyTheme(getSavedThemePreference(), false);

    themeSwatchBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        const choice = btn.getAttribute("data-theme-choice");
        if (choice) applyTheme(choice, true);
      });
    });

    if (themeSwatchesEl) {
      themeSwatchesEl.addEventListener("keydown", (event) => {
        const focusedIdx = themeSwatchBtns.indexOf(document.activeElement);
        if (focusedIdx === -1) return;
        let nextIdx = null;
        if (event.key === "ArrowRight" || event.key === "ArrowDown") {
          nextIdx = (focusedIdx + 1) % themeSwatchBtns.length;
        } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
          nextIdx = (focusedIdx - 1 + themeSwatchBtns.length) % themeSwatchBtns.length;
        }
        if (nextIdx !== null) {
          event.preventDefault();
          const targetBtn = themeSwatchBtns[nextIdx];
          targetBtn.focus();
          const choice = targetBtn.getAttribute("data-theme-choice");
          if (choice) applyTheme(choice, true);
        }
      });
    }

    if (themeAutoBtn) {
      themeAutoBtn.addEventListener("click", () => {
        const pref = getSavedThemePreference();
        if (pref === "auto") {
          applyTheme(resolveTheme("auto"), true);
        } else {
          applyTheme("auto", true);
        }
      });
    }

    if (themeRandomBtn) {
      themeRandomBtn.addEventListener("click", pickRandomTheme);
    }

    if (systemColorQuery && typeof systemColorQuery.addEventListener === "function") {
      systemColorQuery.addEventListener("change", () => {
        if (getSavedThemePreference() === "auto") {
          applyTheme("auto", false);
        }
      });
    }

    document.addEventListener("keydown", (event) => {
      if (event.altKey && !event.ctrlKey && !event.metaKey && event.key.toLowerCase() === "t") {
        event.preventDefault();
        cycleNextTheme();
      }
    });
  }

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function formatTabLabel(url) {
    if (!url) return "New Tab";
    try {
      const parsed = new URL(url);
      return parsed.hostname + (parsed.pathname !== "/" ? parsed.pathname : "");
    } catch (_err) {
      return url;
    }
  }

  function showBanner(message, isSuccess) {
    if (!message) {
      statusBanner.className = "status-banner hidden";
      statusBanner.textContent = "";
      return;
    }
    statusBanner.className = `status-banner ${isSuccess ? "banner-success" : "banner-error"}`;
    statusBanner.textContent = message;
  }

  function showDeletedFutureToast(eventData) {
    if (!toastContainer || !eventData || !Array.isArray(eventData.discarded_pages) || !eventData.discarded_pages.length) {
      return;
    }
    const count = eventData.discarded_pages.length;
    const preview = eventData.discarded_pages
      .slice(0, 2)
      .map((url) => formatTabLabel(url))
      .join(", ");
    const extra = count > 2 ? ` +${count - 2} more` : "";

    const toast = document.createElement("div");
    toast.className = "toast-popup";
    toast.innerHTML = `
      <span class="toast-title">Future Deleted (${count} page${count === 1 ? "" : "s"})</span>
      <span class="toast-body">Cleared: ${escapeHtml(preview + extra)}</span>
    `;
    toastContainer.appendChild(toast);

    window.setTimeout(() => {
      toast.classList.add("is-leaving");
      window.setTimeout(() => {
        if (toast.parentNode) toast.parentNode.removeChild(toast);
      }, 210);
    }, 1800);
  }

  function setActiveHistorySection(view) {
    const isCurrent = view === "current";
    tabCurrentHistoryBtn.classList.toggle("active", isCurrent);
    tabCurrentHistoryBtn.setAttribute("aria-selected", isCurrent ? "true" : "false");
    tabFullHistoryBtn.classList.toggle("active", !isCurrent);
    tabFullHistoryBtn.setAttribute("aria-selected", !isCurrent ? "true" : "false");

    currentHistoryView.classList.toggle("hidden", !isCurrent);
    fullHistoryView.classList.toggle("hidden", isCurrent);
  }

  function renderTabs(state) {
    tabListEl.innerHTML = "";
    state.tabs.forEach((tab) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `tab-item${tab.is_active ? " active" : ""}`;
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-selected", tab.is_active ? "true" : "false");
      btn.title = tab.current_page ? `Tab ${tab.tab_id}: ${tab.current_page}` : `Tab ${tab.tab_id}: New Tab`;

      const idSpan = document.createElement("span");
      idSpan.className = "tab-id-tag";
      idSpan.textContent = `T${tab.tab_id}`;

      const titleSpan = document.createElement("span");
      titleSpan.className = "tab-title";
      titleSpan.textContent = formatTabLabel(tab.current_page);

      btn.appendChild(idSpan);
      btn.appendChild(titleSpan);
      btn.addEventListener("click", () => handleSwitchTab(tab.tab_id));
      tabListEl.appendChild(btn);
    });
  }

  function renderNavAndViewport(activeTab) {
    if (!activeTab) return;
    currentActiveTabId = activeTab.tab_id;

    backBtn.disabled = !activeTab.can_go_back;
    forwardBtn.disabled = !activeTab.can_go_forward;
    if (reloadBtn) {
      reloadBtn.disabled = !activeTab.can_reload;
    }
    urlInput.value = activeTab.current_page || "";
    activeTabBadge.textContent = `Tab ${activeTab.tab_id}`;

    if (!activeTab.current_page) {
      currentPageArea.innerHTML = `
        <div class="page-card page-card-empty">
          <div class="page-kicker">Tab ${escapeHtml(activeTab.tab_id)} &bull; Empty State</div>
          <h2 class="page-host">New Tab</h2>
          <p class="page-note">No page has been visited in this tab yet. Enter a URL above and click Visit.</p>
        </div>
      `;
      return;
    }

    const hostLabel = formatTabLabel(activeTab.current_page);
    currentPageArea.innerHTML = `
      <div class="page-card">
        <div class="page-kicker">Simulated Page &bull; Tab ${escapeHtml(activeTab.tab_id)}</div>
        <h2 class="page-host">${escapeHtml(hostLabel)}</h2>
        <p class="page-url">${escapeHtml(activeTab.current_page)}</p>
        <p class="page-note">
          Placeholder view for <strong>${escapeHtml(hostLabel)}</strong>. External websites are not loaded in this DSA simulation.
        </p>
      </div>
    `;
  }

  function renderCurrentHistory(activeTab) {
    if (!activeTab) {
      historyContainer.innerHTML = `<p class="empty-muted">No active tab.</p>`;
      return;
    }

    const backReversed = [...activeTab.back_stack].reverse();
    const backHtml = backReversed.length
      ? `<ul class="stack-list">${backReversed
          .map(
            (url, idx) =>
              `<li class="stack-item${idx === 0 ? " is-top" : ""}">${escapeHtml(url)}${
                idx === 0 ? '<span class="stack-tag">(Next Back)</span>' : ""
              }</li>`
          )
          .join("")}</ul>`
      : `<p class="empty-muted">Back stack is empty</p>`;

    const currentHtml = activeTab.current_page
      ? `<ul class="stack-list"><li class="stack-item is-current">${escapeHtml(activeTab.current_page)}</li></ul>`
      : `<p class="empty-muted">No current page</p>`;

    const forwardReversed = [...activeTab.forward_stack].reverse();
    const forwardHtml = forwardReversed.length
      ? `<ul class="stack-list">${forwardReversed
          .map(
            (url, idx) =>
              `<li class="stack-item${idx === 0 ? " is-top" : ""}">${escapeHtml(url)}${
                idx === 0 ? '<span class="stack-tag">(Next Forward)</span>' : ""
              }</li>`
          )
          .join("")}</ul>`
      : `<p class="empty-muted">Forward stack is empty</p>`;

    historyContainer.innerHTML = `
      <div class="stack-box">
        <h3>Back Stack (${activeTab.back_stack.length})</h3>
        ${backHtml}
      </div>
      <div class="stack-box">
        <h3>Current Page</h3>
        ${currentHtml}
      </div>
      <div class="stack-box">
        <h3>Forward Stack (${activeTab.forward_stack.length})</h3>
        ${forwardHtml}
      </div>
    `;
  }

  function renderFullHistory(historyData) {
    latestHistoryData = historyData || { entries: [], deleted_future: [], deleted_future_count: 0, total_entries: 0 };

    const allBranches = latestHistoryData.deleted_future || [];
    const allEntries = latestHistoryData.entries || [];

    const filteredBranches =
      historyScope === "active" && currentActiveTabId !== null
        ? allBranches.filter((b) => b.tab_id === currentActiveTabId)
        : allBranches;

    const filteredEntries =
      historyScope === "active" && currentActiveTabId !== null
        ? allEntries.filter((e) => e.tab_id === currentActiveTabId)
        : allEntries;

    const totalDeletedPages = allBranches.reduce((sum, b) => sum + b.discarded_pages.length, 0);
    deletedFutureCountBadge.textContent = `${totalDeletedPages} deleted`;
    deletedBranchesBadge.textContent = `${filteredBranches.length} branch${filteredBranches.length === 1 ? "" : "es"}`;
    timelineCountBadge.textContent = `${filteredEntries.length} entr${filteredEntries.length === 1 ? "y" : "ies"}`;

    if (!filteredBranches.length) {
      deletedFutureContainer.innerHTML = `<p class="empty-muted">No deleted future branches yet. Go Back and visit a new URL to see cleared forward history here.</p>`;
    } else {
      const newestBranches = [...filteredBranches].reverse();
      deletedFutureContainer.innerHTML = `
        <ul class="deleted-branch-list">
          ${newestBranches
            .map((branch) => {
              const fromText = branch.from_page ? escapeHtml(branch.from_page) : "New Tab";
              const pagesHtml = branch.discarded_pages
                .map(
                  (url) => `
                    <div class="discarded-url-item">
                      <span>${escapeHtml(url)}</span>
                      <span class="mini-pill status-deleted">DELETED FUTURE</span>
                    </div>
                  `
                )
                .join("");

              return `
                <li class="deleted-branch-card">
                  <div class="branch-meta">
                    <span>Tab ${escapeHtml(branch.tab_id)} &bull; Action #${escapeHtml(branch.action_number)}</span>
                    <span class="mini-pill status-deleted">${branch.discarded_pages.length} cleared</span>
                  </div>
                  <p class="branch-context">
                    From <strong>${fromText}</strong>, visited <strong>${escapeHtml(branch.replaced_by)}</strong>
                  </p>
                  <div class="discarded-urls">${pagesHtml}</div>
                </li>
              `;
            })
            .join("")}
        </ul>
      `;
    }

    if (!filteredEntries.length) {
      fullHistoryTimeline.innerHTML = `<p class="empty-muted" style="padding: 12px;">No browsing history recorded yet.</p>`;
    } else {
      const newestEntries = [...filteredEntries].reverse();
      fullHistoryTimeline.innerHTML = `
        <table class="log-table">
          <thead>
            <tr>
              <th>#</th>
              <th>Tab</th>
              <th>Type</th>
              <th>URL &amp; Detail</th>
            </tr>
          </thead>
          <tbody>
            ${newestEntries
              .map((entry) => {
                const isDeleted = entry.event_type === "DELETED_FUTURE";
                const chipClass = isDeleted ? "mini-pill status-deleted" : "action-type-chip";
                const label = isDeleted ? "DELETED FUTURE" : entry.event_type;
                return `
                  <tr>
                    <td>#${escapeHtml(entry.entry_number)}</td>
                    <td>Tab ${escapeHtml(entry.tab_id)}</td>
                    <td><span class="${chipClass}">${escapeHtml(label)}</span></td>
                    <td>
                      <div><strong>${escapeHtml(entry.url)}</strong></div>
                      <div class="check-detail">${escapeHtml(entry.detail)}</div>
                    </td>
                  </tr>
                `;
              })
              .join("")}
          </tbody>
        </table>
      `;
    }
  }

  function renderValidation(validation) {
    if (!validation) return;
    const isPass = validation.status === "PASS";
    const statusClass = isPass ? "status-pass" : "status-fail";

    headerPill.className = `status-pill ${statusClass}`;
    headerStatusEl.textContent = validation.status;

    validationBadge.className = `status-badge ${statusClass}`;
    validationBadge.textContent = validation.status;

    validationSummary.textContent = `${validation.summary} (Checked at action #${validation.checked_at_action})`;

    validationChecksList.innerHTML = (validation.checks || [])
      .map((check) => {
        const pillClass = check.passed ? "status-pass" : "status-fail";
        const pillLabel = check.passed ? "PASS" : "FAIL";
        return `
          <li class="check-row">
            <div>
              <span class="check-title">${escapeHtml(check.id)}. ${escapeHtml(check.name)}</span>
              <span class="check-detail">${escapeHtml(check.detail)}</span>
            </div>
            <span class="mini-pill ${pillClass}">${pillLabel}</span>
          </li>
        `;
      })
      .join("");

    validationChecksList.className = `checks-list${showValidationDetails ? "" : " hidden"}`;
  }

  function renderLogs(logs) {
    logCountBadge.textContent = `${logs.length} action${logs.length === 1 ? "" : "s"}`;

    if (!logs.length) {
      logContainer.innerHTML = `<p class="empty-muted" style="padding: 12px;">No actions recorded yet. Visit a URL or open a tab to begin.</p>`;
      return;
    }

    const newestFirst = [...logs].reverse();
    const rowsHtml = newestFirst
      .map((entry) => {
        const isOk = entry.result === "SUCCESS";
        const pillClass = isOk ? "status-pass" : "status-fail";
        return `
          <tr>
            <td>#${escapeHtml(entry.action_number)}</td>
            <td><span class="action-type-chip">${escapeHtml(entry.action_type)}</span></td>
            <td>${escapeHtml(entry.description)}</td>
            <td><span class="mini-pill ${pillClass}">${escapeHtml(entry.result)}</span></td>
          </tr>
        `;
      })
      .join("");

    logContainer.innerHTML = `
      <table class="log-table">
        <thead>
          <tr>
            <th>#</th>
            <th>Action</th>
            <th>Description</th>
            <th>Result</th>
          </tr>
        </thead>
        <tbody>${rowsHtml}</tbody>
      </table>
    `;
  }

  function renderAll(state, logs, validation, historyData) {
    renderTabs(state);
    renderNavAndViewport(state.active_tab);
    renderCurrentHistory(state.active_tab);
    renderFullHistory(historyData);
    renderValidation(validation || state.validation);
    if (logs) {
      renderLogs(logs);
    }
  }

  async function loadInitialData() {
    try {
      const stateResp = await fetch("/api/state");
      let data = await stateResp.json();

      const serverIsFresh =
        (!data.logs || data.logs.length === 0) &&
        data.tab_count === 1 &&
        data.active_tab &&
        !data.active_tab.current_page;

      const savedSnapshot = loadSavedSnapshot();
      if (serverIsFresh && savedSnapshot) {
        const syncResp = await fetch("/api/sync", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ snapshot: savedSnapshot }),
        });
        if (syncResp.ok) {
          const synced = await syncResp.json();
          if (synced && synced.state) {
            saveSnapshot(synced.snapshot);
            renderAll(synced.state, synced.logs || [], synced.validation, synced.history);
            return;
          }
        }
      }

      if (data.snapshot) {
        saveSnapshot(data.snapshot);
      }
      renderAll(data, data.logs || [], data.validation, data.history);
    } catch (_err) {
      showBanner("Failed to connect to the Flask backend.", false);
    }
  }

  async function performAction(endpoint, payload) {
    try {
      const requestBody = Object.assign({}, payload || {});
      if (engineSnapshot) {
        requestBody.snapshot = engineSnapshot;
      }

      const resp = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestBody),
      });
      const data = await resp.json();

      showBanner(data.message, Boolean(data.success));
      if (data.deleted_future_event) {
        showDeletedFutureToast(data.deleted_future_event);
      }
      if (data.snapshot) {
        saveSnapshot(data.snapshot);
      }
      if (data.state) {
        renderTabs(data.state);
        renderNavAndViewport(data.state.active_tab);
        renderCurrentHistory(data.state.active_tab);
      }
      if (data.validation) {
        renderValidation(data.validation);
      }
      if (Array.isArray(data.logs) && data.history) {
        renderLogs(data.logs);
        renderFullHistory(data.history);
      }
    } catch (_err) {
      showBanner("Network error communicating with backend API.", false);
    }
  }

  function handleSwitchTab(tabId) {
    performAction("/api/tabs/switch", { tab_id: tabId });
  }

  newTabBtn.addEventListener("click", async () => {
    await performAction("/api/tabs");
    urlInput.focus();
  });

  backBtn.addEventListener("click", () => {
    performAction("/api/back");
  });

  forwardBtn.addEventListener("click", () => {
    performAction("/api/forward");
  });

  if (reloadBtn) {
    reloadBtn.addEventListener("click", () => {
      performAction("/api/reload");
    });
  }

  visitForm.addEventListener("submit", (event) => {
    event.preventDefault();
    performAction("/api/visit", { url: urlInput.value });
  });

  tabCurrentHistoryBtn.addEventListener("click", () => {
    setActiveHistorySection("current");
  });

  tabFullHistoryBtn.addEventListener("click", () => {
    setActiveHistorySection("full");
  });

  scopeAllBtn.addEventListener("click", () => {
    historyScope = "all";
    scopeAllBtn.classList.add("active-filter");
    scopeActiveBtn.classList.remove("active-filter");
    renderFullHistory(latestHistoryData);
  });

  scopeActiveBtn.addEventListener("click", () => {
    historyScope = "active";
    scopeActiveBtn.classList.add("active-filter");
    scopeAllBtn.classList.remove("active-filter");
    renderFullHistory(latestHistoryData);
  });

  toggleDetailsBtn.addEventListener("click", () => {
    showValidationDetails = !showValidationDetails;
    validationChecksList.className = `checks-list${showValidationDetails ? "" : " hidden"}`;
    toggleDetailsBtn.textContent = showValidationDetails ? "Hide Details" : "Show Details";
  });

  recheckBtn.addEventListener("click", async () => {
    try {
      const resp = engineSnapshot
        ? await fetch("/api/validate", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ snapshot: engineSnapshot }),
          })
        : await fetch("/api/validate");
      const data = await resp.json();
      renderValidation(data);
      showBanner(`Consistency check re-verified: ${data.status}`, data.passed);
    } catch (_err) {
      showBanner("Failed to run consistency check.", false);
    }
  });

  if (winCloseBtn && browserWindow && browserClosedBar) {
    winCloseBtn.addEventListener("click", () => {
      browserWindow.classList.remove("is-fullscreen", "is-minimized");
      browserWindow.classList.add("hidden");
      browserClosedBar.classList.remove("hidden");
    });
  }

  if (winReopenBtn && browserWindow && browserClosedBar) {
    winReopenBtn.addEventListener("click", () => {
      browserClosedBar.classList.add("hidden");
      browserWindow.classList.remove("hidden", "is-minimized");
    });
  }

  if (winMinimizeBtn && browserWindow) {
    winMinimizeBtn.addEventListener("click", () => {
      browserWindow.classList.remove("is-fullscreen");
      browserWindow.classList.toggle("is-minimized");
    });
  }

  if (winFullscreenBtn && browserWindow) {
    winFullscreenBtn.addEventListener("click", () => {
      browserWindow.classList.remove("is-minimized");
      browserWindow.classList.toggle("is-fullscreen");
    });
  }

  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && browserWindow && browserWindow.classList.contains("is-fullscreen")) {
      browserWindow.classList.remove("is-fullscreen");
    }
  });

  document.addEventListener("DOMContentLoaded", () => {
    initThemeSwitcher();
    loadInitialData();
  });
})();
