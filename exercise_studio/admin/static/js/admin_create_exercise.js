async function api(path, opts = {}) {
  const finalOpts = {
    method: opts.method || "GET",
    headers: opts.headers || {},
    body: opts.body,
  };

  const res = await fetch(path, finalOpts);
  const text = await res.text();
  let body = {};
  try {
    body = text ? JSON.parse(text) : {};
  } catch {
    body = { raw: text };
  }

  if (!res.ok) throw body;
  return body;
}

function showMsg(text, ok = true) {
  const el = document.getElementById("msg");
  if (!el) return;
  el.style.display = "block";
  el.className = "card-panel " + (ok ? "green lighten-5" : "red lighten-5");
  el.textContent = text;
}

function initSelect(el) {
  if (window.M?.FormSelect && el) M.FormSelect.init(el);
}

function updateTextFields() {
  if (window.M?.updateTextFields) M.updateTextFields();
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

function readLines(id) {
  return (document.getElementById(id)?.value || "")
    .split("\n")
    .map(x => x.trim())
    .filter(Boolean);
}

function readMediaUrls() {
  return readLines("media_urls").map(url => ({
    type: /(?:youtube\.com|youtu\.be)/i.test(url) || /\.(mp4|webm)$/i.test(url) ? "video"
      : /\.(mp3|wav|ogg)$/i.test(url) ? "audio"
      : /\.(png|jpg|jpeg|gif|webp|svg)$/i.test(url) ? "image"
      : "video",
    title: null,
    url,
    is_local: !/^https?:\/\//i.test(url),
  }));
}

function selectedNumber(id, fallback) {
  return Number(document.getElementById(id)?.value || fallback);
}

function slugify(value) {
  return String(value || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 120);
}

async function main() {
  const kindEl = document.getElementById("kind");
  const domainEl = document.getElementById("domain");
  const scoreTypeEl = document.getElementById("score_type");

  initSelect(kindEl);
  initSelect(scoreTypeEl);

  const domains = await api("/api/domains");

  function refreshDomains() {
    const kind = kindEl.value;
    const filtered = domains.filter(d => d.kind === kind);
    setOptions(domainEl, filtered, d => d.slug, d => `${d.label} (${d.slug})`);
    initSelect(domainEl);
  }

  kindEl.addEventListener("change", refreshDomains);
  refreshDomains();

  const labelEl = document.getElementById("label");
  const slugEl = document.getElementById("slug");
  if (labelEl && slugEl) {
    labelEl.addEventListener("input", () => {
      if (slugEl.dataset.touched === "true") return;
      slugEl.value = slugify(labelEl.value);
      updateTextFields();
    });
    slugEl.addEventListener("input", () => {
      slugEl.dataset.touched = "true";
    });
  }

  const btnYoutube = document.getElementById("btn-youtube-import");
  if (btnYoutube) {
    btnYoutube.addEventListener("click", async (e) => {
      e.preventDefault();

      const youtubeUrl = (document.getElementById("youtube_url")?.value || "").trim();
      if (!youtubeUrl) {
        showMsg("YouTube URL is required", false);
        return;
      }
      if (!domainEl.value) {
        showMsg("Choose a domain first", false);
        return;
      }

      try {
        showMsg("Importing YouTube exercise...", true);
        const out = await api("/api/exercises/import/youtube", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            youtube_url: youtubeUrl,
            kind: kindEl.value,
            domain_slug: domainEl.value,
            label: (document.getElementById("youtube_label")?.value || "").trim() || null,
            minutes_default: selectedNumber("youtube_minutes", 5),
            difficulty_level: selectedNumber("youtube_difficulty", 1),
          }),
        });

        const editBtn = document.getElementById("btn-edit-existing");
        if (editBtn && out.id != null) {
          editBtn.href = "/admin/exercises?exercise_id=" + encodeURIComponent(out.id);
        }

        showMsg(`Imported "${out.label}" id=${out.id}`, true);
      } catch (err) {
        showMsg("YouTube import failed: " + JSON.stringify(err), false);
      }
    });
  }

  document.getElementById("btn-save").addEventListener("click", async (e) => {
    e.preventDefault();

    try {
      const payload = {
        kind: kindEl.value,
        domain_slug: domainEl.value,
        slug: document.getElementById("slug").value.trim() || slugify(document.getElementById("label").value),
        label: document.getElementById("label").value.trim(),
        minutes_default: selectedNumber("minutes_default", 5),
        difficulty_level: selectedNumber("difficulty_level", 1),
        notes: document.getElementById("notes").value || null,
        how_to: readLines("how_to"),
        measurement: document.getElementById("measurement").value || null,
        common_mistakes: readLines("common_mistakes"),
        i18n: {
          he: {
            label: document.getElementById("label").value.trim(),
            notes: document.getElementById("notes").value || null,
            how_to: readLines("how_to"),
            measurement: document.getElementById("measurement").value || null,
            common_mistakes: readLines("common_mistakes"),
          },
          en: {
            label: (document.getElementById("label_en").value || "").trim() || null,
            notes: (document.getElementById("notes_en").value || "").trim() || null,
            how_to: readLines("how_to_en"),
            measurement: (document.getElementById("measurement_en").value || "").trim() || null,
            common_mistakes: readLines("common_mistakes_en"),
          },
        },
        score_type: scoreTypeEl.value,
        score_prompt: (document.getElementById("score_prompt").value || "").trim() || null,
        is_active: !!document.getElementById("is_active").checked,
        media: readMediaUrls(),
      };

      if (!payload.label) {
        showMsg("label is required", false);
        return;
      }
      if (!payload.domain_slug) {
        showMsg("Choose a domain first", false);
        return;
      }

      const out = await api("/api/exercises", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const editBtn = document.getElementById("btn-edit-existing");
      if (editBtn && out && out.id != null) {
        editBtn.href = "/admin/exercises?exercise_id=" + encodeURIComponent(out.id);
      }

      showMsg(`Created "${out.label}" id=${out.id}`, true);
    } catch (err) {
      showMsg("Create failed: " + JSON.stringify(err), false);
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  main().catch(e => showMsg("Init failed: " + JSON.stringify(e), false));
});
