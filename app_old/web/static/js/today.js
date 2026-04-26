function statusColor(status) {
  // pending|completed|partial|skipped
  switch ((status || "").toLowerCase()) {
    case "completed": return "green";
    case "partial": return "orange";
    case "skipped": return "grey";
    default: return "blue";
  }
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

document.addEventListener("DOMContentLoaded", main);
