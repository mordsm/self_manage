async function api(path, opts) {
  const res = await fetch(path, opts);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw body;
  return body;
}

function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

async function loadToday() {
  return api("/api/today");
}

async function loadHourlyReminder() {
  return api("/api/hourly-reminder");
}

function loadLocalProfile() {
  try {
    return JSON.parse(localStorage.getItem("self_manage_profile") || "null");
  } catch (err) {
    console.warn("Could not read local profile", err);
    return null;
  }
}

async function generateToday() {
  return api("/api/today/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      overwrite: true,
      profile: loadLocalProfile(),
    }),
  });
}

function getPlanItems(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.plan_items)) return data.plan_items;
  if (Array.isArray(data.value)) return data.value;
  return [];
}

function subjectClass(kind) {
  const safe = String(kind || "").toLowerCase().replace(/[^a-z0-9_-]/g, "");
  if (["cognitive", "mental", "physical"].includes(safe)) return `subject-${safe}`;
  return "subject-default";
}

const REMINDER_LAST_SPOKEN_KEY = "self_manage_hourly_reminder_last_spoken";
const REMINDER_SPEAKER_LOCK_KEY = "self_manage_hourly_reminder_speaker";
const REMINDER_LOCK_TTL_MS = 20000;

function reminderLang(text) {
  return /[\u0590-\u05ff]/.test(String(text || "")) ? "he-IL" : "en-US";
}

function canOwnReminderSpeaker() {
  try {
    const current = JSON.parse(localStorage.getItem(REMINDER_SPEAKER_LOCK_KEY) || "null") || null;
    const stale = !current || !current.ts || Date.now() - Number(current.ts) > REMINDER_LOCK_TTL_MS;
    if (!stale && current.id !== window.name) return false;
    localStorage.setItem(REMINDER_SPEAKER_LOCK_KEY, JSON.stringify({
      id: window.name,
      ts: Date.now(),
    }));
    return true;
  } catch (_) {
    return true;
  }
}

function speakReminder(text) {
  if (!("speechSynthesis" in window)) return;
  if (!canOwnReminderSpeaker()) return;

  const u = new SpeechSynthesisUtterance(text);
  u.lang = reminderLang(text);
  u.rate = u.lang === "he-IL" ? 0.9 : 0.95;
  u.pitch = 1;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(u);
}

function startHourlyReminder(config) {
  if (!config || !config.enabled || !config.text) return;
  if (!window.name) window.name = `self_manage_${Date.now()}_${Math.random().toString(36).slice(2)}`;

  const intervalMs = Math.max(1, Number(config.interval_minutes || 60)) * 60 * 1000;
  const startHour = Number(config.active_start_hour ?? 0);
  const endHour = Number(config.active_end_hour ?? 24);

  function isInsideActiveHours() {
    const hour = new Date().getHours();
    return hour >= startHour && hour < endHour;
  }

  function maybeSpeak() {
    if (!isInsideActiveHours()) return;
    const lastSpoken = Number(localStorage.getItem(REMINDER_LAST_SPOKEN_KEY) || "0");
    if (Date.now() - lastSpoken < intervalMs) return;
    localStorage.setItem(REMINDER_LAST_SPOKEN_KEY, String(Date.now()));
    speakReminder(config.text);
  }

  setInterval(maybeSpeak, 60 * 1000);
}

function renderToday(items) {
  const box = document.getElementById("list");
  if (!box) {
    console.error("list element not found");
    return;
  }

  if (!items || !items.length) {
    box.innerHTML = `<div class="col s12"><div class="card-panel grey lighten-4">No plan for today.</div></div>`;
    return;
  }

  box.innerHTML = items.map((item) => {
    const ex = item.exercise || {};
    const planItemId = item.plan_item_id || item.id;
    const label = ex.label || item.label || ex.slug || "Exercise";
    const kind = item.kind || ex.kind || "";
    const domain = item.domain || ex.domain || {};
    const domainLabel = domain.label || domain.slug || "";
    const minutes = ex.minutes_default ?? item.minutes_default ?? item.minutes ?? "";
    const kindClass = subjectClass(kind);

    return `
      <div class="col s12 m6 l4">
        <div class="card exercise-card ${kindClass}">
          <div class="card-content">
            <div class="subject-thumb" aria-hidden="true"></div>
            <div class="exercise-kind">${escapeHtml(kind || "general")}</div>
            <span class="card-title">${escapeHtml(label)}</span>
            <div class="grey-text text-darken-1">
              ${escapeHtml(domainLabel || kind)}${minutes ? ` • ${minutes} min` : ""}
            </div>
          </div>
          <div class="card-action">
            <a class="teal-text" href="/static/session.html?plan_item_id=${encodeURIComponent(planItemId)}">Open</a>
          </div>
        </div>
      </div>
    `;
  }).join("");
}

function setMeta(text) {
  const meta = document.getElementById("meta");
  if (meta) meta.textContent = text;
}

function showError(err) {
  const row = document.getElementById("error");
  const text = document.getElementById("error-text");
  if (!row || !text) return;

  row.style.display = "";
  text.textContent = typeof err === "string" ? err : JSON.stringify(err, null, 2);
}

function clearError() {
  const row = document.getElementById("error");
  const text = document.getElementById("error-text");
  if (row) row.style.display = "none";
  if (text) text.textContent = "";
}

async function loadOrGenerateToday() {
  clearError();
  setMeta("Loading today plan...");

  let data = await loadToday();
  let items = getPlanItems(data);

  if (!items.length) {
    setMeta("Generating today plan...");
    data = await generateToday();
    items = getPlanItems(data);
  }

  renderToday(items);

  const planDate = data.plan_date || "";
  setMeta(planDate ? `Plan date: ${planDate}` : `Items: ${items.length}`);
}

document.addEventListener("DOMContentLoaded", () => {
  loadOrGenerateToday().catch((e) => {
    console.error(e);
    showError(e);
    setMeta("Failed to load today plan");
  });

  loadHourlyReminder()
    .then(startHourlyReminder)
    .catch((err) => console.warn("Hourly reminder is not available", err));

  const btnGenerate = document.getElementById("btn-generate");
  if (btnGenerate) {
    btnGenerate.addEventListener("click", async (ev) => {
      ev.preventDefault();
      try {
        clearError();
        setMeta("Generating today plan...");
        const data = await generateToday();
        const items = getPlanItems(data);
        renderToday(items);
        const planDate = data.plan_date || "";
        setMeta(planDate ? `Plan date: ${planDate}` : `Items: ${items.length}`);
      } catch (e) {
        console.error(e);
        showError(e);
      }
    });
  }
});
