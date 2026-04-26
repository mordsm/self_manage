function statusColor(status) {
  // pending|completed|partial|skipped
  switch ((status || "").toLowerCase()) {
    case "completed": return "green";
    case "partial": return "orange";
    case "skipped": return "grey";
    default: return "blue";
  }
}


async function loadToday() {
  return api("/api/today");
}










function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function showError(obj) {
  const err = document.getElementById("error");
  const txt = document.getElementById("error-text");
  err.style.display = "block";
  txt.textContent = (typeof obj === "string") ? obj : JSON.stringify(obj, null, 2);
}

function renderPlan(plan) {
  const meta = document.getElementById("meta");
  const list = document.getElementById("list");

  meta.innerHTML = `
    <div>
      <span class="mono">date:</span> ${escapeHtml(plan.plan_date)}
      &nbsp;|&nbsp;
      <span class="mono">algorithm:</span> ${escapeHtml(plan.algorithm_version)}
      &nbsp;|&nbsp;
      <span class="mono">items:</span> ${plan.items?.length ?? 0}
    </div>
  `;

  list.innerHTML = "";

  (plan.items || []).forEach((it) => {
    const color = statusColor(it.status);
    const order = it.order ?? "";
    const kind = it.kind ?? "";
    const domain = it.domain?.slug ?? "";
    const label = it.exercise?.label ?? it.exercise?.slug ?? "exercise";
    const slug = it.exercise?.slug ?? "";
    const minutes = it.minutes_planned ?? it.exercise?.minutes_default ?? "";
    const planItemId = it.plan_item_id;

    const href = planItemId
      ? `/static/session.html?plan_item_id=${encodeURIComponent(planItemId)}`
      : "#!";

    const disabled = planItemId ? "" : "disabled";

    list.innerHTML += `
      <div class="col s12 m6 l4">
        <div class="card exercise-tile ${escapeHtml(kind)} hoverable">
          <div class="card-content" style="padding:0;">
            <a href="${href}" style="display:block; padding:14px; color:inherit;">

              <!-- ONLY VALUES -->
              <div class="exercise-values mono" style="
                  background: rgba(0,0,0,0.35);
                  color: white;
                  padding: 10px 12px;
                  border-radius: 10px;
                  display: inline-block;
                ">
                <div>${escapeHtml(domain)}</div>
                <div>${escapeHtml(slug)}</div>
                <div>${escapeHtml(minutes)} min</div>
              </div>

            </a>
          </div>
        </div>
      </div>
    `;
  });
}


async function fetchToday() {
  const res = await fetch("/api/today");
  if (!res.ok) {
    // if no plan, server returns 404 with detail; show friendly toast
    const body = await res.json().catch(() => ({}));
    if (res.status === 404) {
      M.toast({ html: "No plan for today. Click 'Generate today'.", classes: "orange" });
      document.getElementById("meta").textContent = "No plan for today.";
      document.getElementById("list").innerHTML = "";
      return;
    }
    throw body;
  }
  return res.json();
}

async function generateToday(overwrite = true) {
  const res = await fetch("/api/today/generate", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ overwrite }),   // <-- FIX
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw body;
  }
  return res.json();
}


async function main() {
  document.getElementById("btn-generate").addEventListener("click", async () => {
    try {
      M.toast({ html: "Generating…", classes: "teal" });
      const plan = await generateToday(true);
      renderPlan(plan);
      M.toast({ html: "Plan ready.", classes: "green" });
    } catch (e) {
      showError(e);
      M.toast({ html: "Generate failed.", classes: "red" });
    }
  });

  try {
    const plan = await fetchToday();
    if (plan) renderPlan(plan);
  } catch (e) {
    showError(e);
  }
}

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
    console.error("today-list element not found");
    return;
  }

  if (!items || !items.length) {
    box.innerHTML = `<div class="grey-text">No plan for today.</div>`;
    return;
  }
  



  box.innerHTML = items.map((item) => {
  const planItemId = item.plan_item_id || item.id;
  const ex = item.exercise || {};

  return `
    <div class="col s12 m6 l4">
      <div class="card">
        <div class="card-content">
          <span class="card-title">${escapeHtml(ex.label || "Exercise")}</span>
          <p class="grey-text">
            ${escapeHtml(item.kind || "")}
            ${ex.minutes_default ? `• ${ex.minutes_default} min` : ""}
          </p>
        </div>
        <div class="card-action">
          <a href="/static/session.html?plan_item_id=${planItemId}" class="teal-text">Open</a>
        </div>
      </div>
    </div>
  `;
  }).join("");
}

async function loadOrGenerateToday() {
  let data = await loadToday();
  let items = getPlanItems(data);

  console.log("GET /api/today response:", data);
  console.log("parsed items:", items);

  if (!items.length) {
    data = await generateToday();
    items = getPlanItems(data);
    console.log("POST /api/today/generate response:", data);
    console.log("parsed generated items:", items);
  }

  renderToday(items);
}

document.addEventListener("DOMContentLoaded", () => {
  loadOrGenerateToday().catch((e) => {
    console.error(e);
    const box = document.getElementById("today-list");
    if (box) {
      box.innerHTML = `<div class="red-text">Failed to load today plan.</div>`;
    }
  });
});
