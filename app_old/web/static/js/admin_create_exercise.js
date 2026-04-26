async function api(path, opts = {}) {
  const finalOpts = {
    method: opts.method || "GET",
    headers: opts.headers || {},
    body: opts.body,
  };

  console.log("API:", finalOpts.method, path, finalOpts);

  const res = await fetch(path, finalOpts);

  const text = await res.text();              // read raw first
  let body = {};
  try { body = text ? JSON.parse(text) : {}; } catch { body = { raw: text }; }

  if (!res.ok) throw body;
  return body;
}
function showMsg(text, ok=true) {
  const el = document.getElementById("msg");
  el.style.display = "block";
  el.className = "card-panel " + (ok ? "green lighten-5" : "red lighten-5");
  el.textContent = text;
}

function setOptions(selectEl, items, getValue, getLabel) {
  selectEl.innerHTML = "";
  for (const it of items) {
    const opt = document.createElement("option");
    opt.value = getValue(it);
    opt.textContent = getLabel(it);
    selectEl.appendChild(opt);
  }
}

async function main() {
  const kindEl = document.getElementById("kind");
  const domainEl = document.getElementById("domain");
  const scoreTypeEl = document.getElementById("score_type");

  M.FormSelect.init(kindEl);
  M.FormSelect.init(scoreTypeEl);

  const domains = await api("/api/domains");

  function refreshDomains() {
    const kind = kindEl.value;
    const filtered = domains.filter(d => d.kind === kind);
    setOptions(domainEl, filtered, d => d.slug, d => `${d.label} (${d.slug})`);
    M.FormSelect.init(domainEl);
  }

  kindEl.addEventListener("change", refreshDomains);
  refreshDomains();

 document.getElementById("btn-save").addEventListener("click", async (e) => {
  e.preventDefault();

  try {
    const payload = {
      kind: kindEl.value,
      domain_slug: domainEl.value,
      slug: document.getElementById("slug").value.trim(),
      label: document.getElementById("label").value.trim(),
      minutes_default: Number(document.getElementById("minutes_default").value || 5),
      difficulty_level: Number(document.getElementById("difficulty_level").value || 1),
      notes: document.getElementById("notes").value || null,
      how_to: (document.getElementById("how_to").value || "")
        .split("\n").map(x => x.trim()).filter(Boolean),
      measurement: document.getElementById("measurement").value || null,
      common_mistakes: (document.getElementById("common_mistakes").value || "")
        .split("\n").map(x => x.trim()).filter(Boolean),
      score_type: scoreTypeEl.value,
      score_prompt: (document.getElementById("score_prompt").value || "").trim() || null,
      is_active: !!document.getElementById("is_active").checked,
    };

    if (!payload.slug || !payload.label) {
      showMsg("slug and label are required", false);
      return;
    }

    const out = await api("/api/exercises", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    // Update the "Edit existing" link to jump to the created exercise
    const editBtn = document.getElementById("btn-edit-existing");
    if (editBtn && out && out.id != null) {
      editBtn.href = "/static/admin_exercises.html?exercise_id=" + encodeURIComponent(out.id);
    }

    const media = (document.getElementById("media_urls").value || "")
      .split("\n").map(x=>x.trim()).filter(Boolean)
      .map(url => ({
        type: url.match(/\.(mp4|webm)$/i) ? "video"
            : url.match(/\.(mp3|wav|ogg)$/i) ? "audio"
            : url.match(/\.(png|jpg|jpeg|gif|webp)$/i) ? "image"
            : "file",
        title: null,
        url,
        is_local: !/^https?:\/\//i.test(url),
      }));

        payload.media = media;




    showMsg("Created ✅ id=" + out.id, true);
  } catch (err) {
    showMsg("Create failed: " + JSON.stringify(err), false);
  }
});




}

document.addEventListener("DOMContentLoaded", () => {
  main().catch(e => showMsg("Init failed: " + JSON.stringify(e), false));
});
