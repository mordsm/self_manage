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

async function generateToday() {
  return api("/api/today/generate", { method: "POST" });
}

function getPlanItems(data) {
  if (Array.isArray(data)) return data;
  if (Array.isArray(data.items)) return data.items;
  if (Array.isArray(data.plan_items)) return data.plan_items;
  if (Array.isArray(data.value)) return data.value;
  return [];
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
    const minutes = ex.minutes_default ?? item.minutes_default ?? item.minutes ?? "";

    return `
      <div class="col s12 m6 l4">
        <div class="card white">
          <div class="card-content">
            <span class="card-title">${escapeHtml(label)}</span>
            <div class="grey-text text-darken-1">
              ${escapeHtml(kind)}${minutes ? ` • ${minutes} min` : ""}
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