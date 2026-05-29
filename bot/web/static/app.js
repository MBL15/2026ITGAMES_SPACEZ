/**
 * TrueConf Admin Dashboard — live sync with the messenger bot (SSE + shared state file).
 */

const STORAGE_TOKEN = "tc_dashboard_token";
const STORAGE_AUTOREFRESH = "tc_autorefresh";

const $ = (sel) => document.querySelector(sel);

const els = {
  serverName: $("#server-name"),
  statusBar: $("#status-bar"),
  statusText: $("#status-text"),
  metricPro: $("#metric-pro"),
  metricGroup: $("#metric-group"),
  metricRunning: $("#metric-running"),
  reportWindow: $("#report-window"),
  toggleReports: $("#toggle-reports"),
  conferencesList: $("#conferences-list"),
  updatedAt: $("#updated-at"),
  btnRefresh: $("#btn-refresh"),
  btnSettings: $("#btn-settings"),
  settingsModal: $("#settings-modal"),
  inputToken: $("#input-token"),
  inputAutorefresh: $("#input-autorefresh"),
  btnCloseSettings: $("#btn-close-settings"),
};

let activeTab = "upcoming";
let refreshTimer = null;
let eventSource = null;
let lastStateRevision = null;
let suppressToggleEvent = false;

function getToken() {
  return localStorage.getItem(STORAGE_TOKEN) || "";
}

function apiHeaders() {
  const headers = { Accept: "application/json" };
  const token = getToken();
  if (token) headers["X-Dashboard-Token"] = token;
  return headers;
}

function eventsUrl() {
  const token = getToken();
  const params = new URLSearchParams();
  if (token) params.set("dashboard_token", token);
  const qs = params.toString();
  return qs ? `/api/events?${qs}` : "/api/events";
}

async function apiFetch(path, options = {}) {
  const res = await fetch(path, {
    ...options,
    headers: { ...apiHeaders(), ...options.headers },
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

function setStatus(ok, text) {
  els.statusBar.classList.toggle("status-bar--ok", ok);
  els.statusBar.classList.toggle("status-bar--error", !ok);
  els.statusText.textContent = text;
}

function formatTime(iso) {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("ru-RU", {
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  } catch {
    return iso;
  }
}

function renderConferenceCard(item) {
  const stateClass =
    item.state === "running" ? "badge--running" : "badge--stopped";
  const modeBadge = item.is_group
    ? '<span class="badge badge--group">Групповая</span>'
    : "";

  return `
    <article class="conf-card">
      <div class="conf-card__head">
        <h3 class="conf-card__title">${escapeHtml(item.topic)}</h3>
        <span class="badge ${stateClass}">${escapeHtml(item.state || "—")}</span>
        ${modeBadge}
      </div>
      <p class="conf-card__meta"><strong>Владелец:</strong> ${escapeHtml(item.owner)}</p>
      <p class="conf-card__meta"><strong>Начало:</strong> ${escapeHtml(item.start_time)}</p>
      <p class="conf-card__meta"><strong>Режим:</strong> ${escapeHtml(item.mode || "—")}</p>
      <a class="conf-card__link" href="${escapeAttr(item.url)}" target="_blank" rel="noopener">
        Открыть конференцию →
      </a>
    </article>
  `;
}

function escapeHtml(s) {
  if (s == null) return "";
  return String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function escapeAttr(s) {
  return escapeHtml(s).replace(/'/g, "&#39;");
}

function renderConferences(items, emptyText) {
  if (!items.length) {
    els.conferencesList.innerHTML = `<p class="empty">${escapeHtml(emptyText)}</p>`;
    return;
  }
  els.conferencesList.innerHTML = items.map(renderConferenceCard).join("");
}

const emptyTexts = {
  upcoming: "Нет запланированных конференций на ближайшие 24 часа",
  running: "Нет активных конференций",
  scheduled: "Нет конференций с расписанием",
};

function applySyncPayload(payload) {
  if (!payload || payload.error) {
    throw new Error(payload?.error || "Пустой ответ синхронизации");
  }

  const summary = payload.summary;
  els.serverName.textContent = summary.server;
  els.metricPro.textContent = summary.pro_licenses_in_use;
  els.metricGroup.textContent = summary.group_conferences_active;
  els.metricRunning.textContent = summary.running_conferences_total;
  els.reportWindow.textContent = `Окно: ${summary.report_window}`;
  els.updatedAt.textContent = formatTime(summary.updated_at);

  const revision = payload.state_revision ?? summary.state_revision;
  if (revision !== lastStateRevision) {
    lastStateRevision = revision;
    suppressToggleEvent = true;
    els.toggleReports.checked = summary.hourly_reports_enabled;
    suppressToggleEvent = false;
  }

  const tabData = payload.conferences?.[activeTab];
  if (tabData) {
    renderConferences(tabData.items || [], emptyTexts[activeTab]);
  }
}

async function refreshAll() {
  els.btnRefresh.classList.add("spin");
  try {
    setStatus(false, "Обновление…");
    const payload = await apiFetch("/api/sync");
    applySyncPayload(payload);
    setStatus(true, "Данные актуальны");
  } catch (e) {
    setStatus(false, `Ошибка: ${e.message}`);
    els.conferencesList.innerHTML = `<p class="empty empty--error">${escapeHtml(e.message)}</p>`;
  } finally {
    setTimeout(() => els.btnRefresh.classList.remove("spin"), 600);
  }
}

async function toggleReports(enabled) {
  const result = await apiFetch("/api/settings/reports", {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ enabled }),
  });
  lastStateRevision = result.state_revision;
}

function closeEventSource() {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }
}

function setupLiveSync() {
  closeEventSource();
  const autorefresh = localStorage.getItem(STORAGE_AUTOREFRESH) !== "false";
  if (!autorefresh) {
    return;
  }

  eventSource = new EventSource(eventsUrl());
  eventSource.onmessage = (event) => {
    try {
      const payload = JSON.parse(event.data);
      if (payload.error) {
        setStatus(false, "Ошибка потока обновлений");
        return;
      }
      applySyncPayload(payload);
      setStatus(true, "Синхронизация с ботом");
    } catch (e) {
      setStatus(false, e.message);
    }
  };
  eventSource.onerror = () => {
    setStatus(false, "Поток обновлений переподключается…");
  };
}

function setupTabs() {
  document.querySelectorAll(".tabs__btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tabs__btn").forEach((b) => b.classList.remove("tabs__btn--active"));
      btn.classList.add("tabs__btn--active");
      activeTab = btn.dataset.tab;
      refreshAll();
    });
  });
}

function setupAutorefresh() {
  if (refreshTimer) clearInterval(refreshTimer);
  const enabled = localStorage.getItem(STORAGE_AUTOREFRESH) !== "false";
  els.inputAutorefresh.checked = enabled;
  setupLiveSync();
  if (enabled) {
    refreshTimer = setInterval(refreshAll, 30000);
  } else {
    closeEventSource();
  }
}

function openSettings() {
  els.inputToken.value = getToken();
  els.inputAutorefresh.checked = localStorage.getItem(STORAGE_AUTOREFRESH) !== "false";
  els.settingsModal.showModal();
}

document.addEventListener("DOMContentLoaded", () => {
  setupTabs();

  els.btnRefresh.addEventListener("click", refreshAll);

  els.toggleReports.addEventListener("change", async () => {
    if (suppressToggleEvent) return;
    const enabled = els.toggleReports.checked;
    try {
      await toggleReports(enabled);
      setStatus(true, enabled ? "Отчёты включены (бот синхронизирован)" : "Отчёты отключены (бот синхронизирован)");
      await refreshAll();
    } catch (e) {
      els.toggleReports.checked = !enabled;
      setStatus(false, e.message);
    }
  });

  els.btnSettings.addEventListener("click", openSettings);
  els.btnCloseSettings.addEventListener("click", () => els.settingsModal.close());

  els.settingsModal.querySelector("form").addEventListener("submit", (e) => {
    e.preventDefault();
    localStorage.setItem(STORAGE_TOKEN, els.inputToken.value.trim());
    localStorage.setItem(
      STORAGE_AUTOREFRESH,
      els.inputAutorefresh.checked ? "true" : "false"
    );
    els.settingsModal.close();
    setupAutorefresh();
    refreshAll();
  });

  setupAutorefresh();
  refreshAll();
});
