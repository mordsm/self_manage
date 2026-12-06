/* -----------------------------
   Helpers
--------------------------------*/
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

const PATH_SLASH = "/";

function selfBasePath() {
  const path = window.location.pathname || "";
  return path === `${PATH_SLASH}self` || path.startsWith(`${PATH_SLASH}self${PATH_SLASH}`)
    ? `${PATH_SLASH}self`
    : "";
}

function selfLocalPath(path) {
  const value = String(path || "").trim();
  if (!value) return "";
  if (/^(https?:|data:|blob:)/i.test(value)) return value;
  if (value === `${PATH_SLASH}self` || value.startsWith(`${PATH_SLASH}self${PATH_SLASH}`)) {
    return value;
  }
  if (value.startsWith(PATH_SLASH)) return `${selfBasePath()}${value}`;
  return `${selfBasePath()}${PATH_SLASH}${value}`;
}

function normalizeMediaUrl(type, url) {
  const value = String(url || "").trim();
  if (type !== "image" || !value) return value;
  if (/^(https?:|data:|blob:)/i.test(value)) return value;
  if (value.startsWith(PATH_SLASH)) return value;
  if (/^static\/img\//i.test(value)) return `/${value}`;
  if (/^img\//i.test(value)) return `/static/${value}`;
  return `/static/img/${value}`;
}

async function loadMedia(exerciseId) {
  return api(`/api/exercises/${encodeURIComponent(exerciseId)}/media`);
}

async function addMedia(exerciseId, payload) {
  return api(`/api/exercises/${encodeURIComponent(exerciseId)}/media`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

async function uploadMediaFile(file) {
  const data = new FormData();
  data.append("file", file);

  const res = await fetch("/api/media/upload", {
    method: "POST",
    body: data,
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw body;
  return body;
}

async function deleteMedia(exerciseId, mediaId) {
  return api(`/api/exercises/${encodeURIComponent(exerciseId)}/media/${encodeURIComponent(mediaId)}`, {
    method: "DELETE",
  });
}

function renderMediaList(exerciseId, items) {
  const box = document.getElementById("media-list");
  if (!box) return;

  if (!items || !items.length) {
    box.innerHTML = `<div class="grey-text">No media yet.</div>`;
    return;
  }

  box.innerHTML = items.map(m => {
    const mediaUrl = selfLocalPath(m.url);
    return `
    <div style="display:flex; gap:10px; align-items:center; margin:6px 0;">
      <div style="flex:1;">
        <b>${escapeHtml(m.type || m.media_type)}</b>
        ${m.title ? " — " + escapeHtml(m.title) : ""}
        <div class="grey-text" style="font-size:0.9em;">${escapeHtml(m.url)}</div>
      </div>
      <a href="${escapeHtml(mediaUrl)}" target="_blank" class="btn-flat teal-text">open</a>
      <button class="btn-flat red-text" data-del-media="${m.id}">delete</button>
    </div>
  `;
  }).join("");

  box.querySelectorAll("[data-del-media]").forEach(btn => {
    btn.addEventListener("click", async () => {
      const mediaId = btn.getAttribute("data-del-media");
      try {
        await deleteMedia(exerciseId, mediaId);
        const fresh = await loadMedia(exerciseId);
        renderMediaList(exerciseId, fresh.value || fresh.items || []);
        showMsg("Media deleted ✅", true);
      } catch (e) {
        showMsg("Delete media failed: " + JSON.stringify(e), false);
      }
    });
  });
}




function showMsg(text, ok = true) {
  const el = document.getElementById("msg");
  if (!el) return;
  el.style.display = "block";
  el.className = "card-panel " + (ok ? "green lighten-5" : "red lighten-5");
  el.textContent = text;
}

function initSelect(el) {
  if (!el) return;
  M.FormSelect.init(el);
}

function initSelectById(id) {
  initSelect(document.getElementById(id));
}

function setSelectOptions(selectEl, items, getValue, getLabel) {
  if (!selectEl) return;
  selectEl.innerHTML = "";
  for (const it of items) {
    const opt = document.createElement("option");
    opt.value = getValue(it);
    opt.textContent = getLabel(it);
    selectEl.appendChild(opt);
  }
}

function qs(name) {
  return new URLSearchParams(window.location.search).get(name);
}

function linesFrom(id) {
  return (document.getElementById(id)?.value || "")
    .split("\n")
    .map((x) => x.trim())
    .filter(Boolean);
}

/* -----------------------------
   API
--------------------------------*/
async function loadExercises() {
  return api("/api/exercises");
}

async function loadExerciseById(id) {
  return api(`/api/exercises/${encodeURIComponent(id)}`);
}

async function updateExercise(exerciseId, payload) {
  return api(`/api/exercises/${encodeURIComponent(exerciseId)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

/* -----------------------------
   Form
--------------------------------*/
function fillEditForm(ex) {
  const $ = (id) => document.getElementById(id);

  $("edit_label").value = ex.label || "";
  $("edit_minutes").value = ex.minutes_default ?? 0;
  $("edit_difficulty").value = ex.difficulty_level ?? 1;
  $("edit_notes").value = ex.notes || "";
  $("edit_how_to").value = (ex.how_to || []).join("\n");
  $("edit_measurement_en").value = ex.i18n?.en?.measurement || "";
  $("edit_label_en").value = ex.i18n?.en?.label || "";
  $("edit_notes_en").value = ex.i18n?.en?.notes || "";
  $("edit_how_to_en").value = (ex.i18n?.en?.how_to || []).join("\n");

  const cm = $("edit_common_mistakes");
  if (cm) cm.value = (ex.common_mistakes || []).join("\n");
  const cmEn = $("edit_common_mistakes_en");
  if (cmEn) cmEn.value = (ex.i18n?.en?.common_mistakes || []).join("\n");

  M.updateTextFields();
  document
    .querySelectorAll("textarea.materialize-textarea")
    .forEach((t) => M.textareaAutoResize(t));
}

function readPayloadFromForm() {
  const $ = (id) => document.getElementById(id);

  const payload = {
    label: ($("edit_label")?.value || "").trim() || null,
    minutes_default: Number($("edit_minutes")?.value || 0),
    difficulty_level: Number($("edit_difficulty")?.value || 1),
    notes: ($("edit_notes")?.value || "").trim() || null,
    how_to: linesFrom("edit_how_to"),
    i18n: {
      he: {
        label: ($("edit_label")?.value || "").trim() || null,
        notes: ($("edit_notes")?.value || "").trim() || null,
        how_to: linesFrom("edit_how_to"),
        common_mistakes: linesFrom("edit_common_mistakes"),
      },
      en: {
        label: ($("edit_label_en")?.value || "").trim() || null,
        notes: ($("edit_notes_en")?.value || "").trim() || null,
        how_to: linesFrom("edit_how_to_en"),
        measurement: ($("edit_measurement_en")?.value || "").trim() || null,
        common_mistakes: linesFrom("edit_common_mistakes_en"),
      },
    },
  };

  const cm = $("edit_common_mistakes");
  if (cm) {
    payload.common_mistakes = linesFrom("edit_common_mistakes");
    payload.i18n.he.common_mistakes = payload.common_mistakes;
  }

  return payload;
}

/* -----------------------------
   Main init
--------------------------------*/
async function initEditSection() {
  const exSelect = document.getElementById("ex_select");
  const btnUpdate = document.getElementById("btn-update");
  if (!exSelect || !btnUpdate) return;

  let exercises = [];
  let byId = new Map();

  try {
    exercises = await loadExercises();
    byId = new Map(exercises.map((x) => [String(x.id), x])); // ✅ scope fixed
  } catch (e) {
    showMsg("Failed to load exercises: " + JSON.stringify(e), false);
    return;
  }

  if (!exercises.length) {
    showMsg("No exercises in DB.", false);
    return;
  }

  setSelectOptions(
    exSelect,
    exercises,
    (x) => String(x.id),
    (x) => `${x.kind} | ${x.label} (${x.slug}) [id=${x.id}]`
  );
  initSelect(exSelect);

  async function refreshSelected() {
    const id = exSelect.value;
    try {
      const fresh = await loadExerciseById(id); // ✅ always use server truth
      fillEditForm(fresh);
      // load media for selected exercise
      try {
        const m = await loadMedia(id);
        const items = m.value || m.items || [];
        renderMediaList(id, items);
      } catch (e) {
        const box = document.getElementById("media-list");
        if (box) box.textContent = "Failed to load media: " + JSON.stringify(e);
      }

    } catch (e) {
      showMsg("Failed to load exercise: " + JSON.stringify(e), false);
    }
  }

  exSelect.addEventListener("change", refreshSelected);

  // ✅ choose initial selection:
  const wanted = qs("exercise_id");
  if (wanted && byId.has(wanted)) {
    exSelect.value = wanted;
  } else {
    exSelect.value = String(exercises[0].id);
  }
  initSelect(exSelect);
  await refreshSelected();
  initSelectById("media_type"); // init the media type select

const btnAddMedia = document.getElementById("btn-media-add");
if (btnAddMedia) {
  const fileInput = document.getElementById("media_file");
  if (fileInput) {
    fileInput.addEventListener("change", () => {
      if (!fileInput.files?.length) return;
      const mediaType = document.getElementById("media_type");
      if (mediaType) {
        mediaType.value = "image";
        initSelect(mediaType);
      }
    });
  }

  btnAddMedia.addEventListener("click", async (e) => {
    e.preventDefault();

    const exerciseId = exSelect.value;

    let type = document.getElementById("media_type")?.value || "video";
    const title = (document.getElementById("media_title")?.value || "").trim() || null;
    const selectedFile = fileInput?.files?.[0] || null;
    let rawUrl = (document.getElementById("media_url")?.value || "").trim();

    if (selectedFile) {
      type = "image";
      const mediaType = document.getElementById("media_type");
      if (mediaType) {
        mediaType.value = "image";
        initSelect(mediaType);
      }
      showMsg("Uploading image...", true);
      const uploaded = await uploadMediaFile(selectedFile);
      rawUrl = uploaded.url;
      const urlInput = document.getElementById("media_url");
      if (urlInput) urlInput.value = rawUrl;
      M.updateTextFields();
    }

    const url = normalizeMediaUrl(type, rawUrl);
    const is_local = !!document.getElementById("media_is_local")?.checked || !/^https?:\/\//i.test(url);

    if (!url) {
      showMsg("URL is required", false);
      return;
    }

    try {
      await addMedia(exerciseId, { type, title, url, is_local });

      // clear inputs
      const t = document.getElementById("media_title"); if (t) t.value = "";
      const u = document.getElementById("media_url"); if (u) u.value = "";
      const l = document.getElementById("media_is_local"); if (l) l.checked = false;
      if (fileInput) fileInput.value = "";
      const filePath = document.querySelector(".file-path-wrapper .file-path");
      if (filePath) filePath.value = "";
      M.updateTextFields();

      const fresh = await loadMedia(exerciseId);
      renderMediaList(exerciseId, fresh.value || fresh.items || []);
      showMsg("Media added ✅", true);
    } catch (err) {
      showMsg("Add media failed: " + JSON.stringify(err), false);
    }
  });
}





  btnUpdate.addEventListener("click", async (e) => {
    e.preventDefault();

    const id = exSelect.value;
    const payload = readPayloadFromForm();

    try {
      await updateExercise(id, payload);
      showMsg("Updated ✅", true);

      // refresh from server + update option label
      const fresh = await loadExerciseById(id);
      const opt = exSelect.querySelector(
        `option[value="${CSS.escape(String(id))}"]`
      );
      if (opt) {
        opt.textContent = `${fresh.kind} | ${fresh.label} (${fresh.slug}) [id=${fresh.id}]`;
      }
      initSelect(exSelect);
      fillEditForm(fresh);
    } catch (e2) {
      showMsg("Update failed: " + JSON.stringify(e2), false);
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  initEditSection().catch((e) => showMsg(JSON.stringify(e), false));
});
