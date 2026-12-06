console.log("session.js loaded");

function qs(name) {
  return new URLSearchParams(window.location.search).get(name);
}

function $id(id) {
  return document.getElementById(id);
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

function escapeHtml(s) {
  return String(s ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setCardBgByKind(kind) {
  const card = document.querySelector(".exercise-card");
  if (!card) return;
  const safe = (kind || "").toLowerCase().replace(/[^a-z0-9_\-]/g, "");
  const bgByKind = {
    cognitive: "/static/img/bg_cognitive.png",
    physical: "/static/img/bg_physical.png",
    mental: "/static/img/spaced_recall_bg.png",
  };
  card.style.setProperty("--card-bg", `url("${bgByKind[safe] || bgByKind.mental}")`);
}

function isEmptyObject(x) {
  return x && typeof x === "object" && !Array.isArray(x) && Object.keys(x).length === 0;
}

function showError(obj) {
  if (obj == null) return;
  if (typeof obj === "string" && obj.trim() === "") return;
  if (isEmptyObject(obj)) return;

  console.error(obj);

  const err = $id("error");
  const txt = $id("error-text");
  if (!err || !txt) return;

  err.style.display = "block";

  if (obj instanceof Error) {
    txt.textContent = obj.stack || obj.message || String(obj);
    return;
  }

  if (obj && typeof obj === "object" && "detail" in obj) {
    txt.textContent =
      typeof obj.detail === "string"
        ? obj.detail
        : JSON.stringify(obj.detail, null, 2);
    return;
  }

  txt.textContent = typeof obj === "string" ? obj : JSON.stringify(obj, null, 2);
}

function clearError() {
  const err = $id("error");
  const txt = $id("error-text");
  if (err) err.style.display = "none";
  if (txt) txt.textContent = "";
}

function setLoadStatus(message) {
  const el = $id("load-status");
  if (el) el.textContent = message || "";
}

function toast(msg, cls = "teal") {
  if (window.M && M.toast) M.toast({ html: msg, classes: cls });
}

function fmtMMSS(totalSec) {
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  return String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
}

function optionalNumber(id) {
  const raw = ($id(id)?.value || "").trim();
  if (!raw) return null;
  const value = Number(raw);
  if (!Number.isFinite(value)) {
    throw new Error(`${id} must be a valid number`);
  }
  return value;
}

function setFieldValue(id, value) {
  const element = $id(id);
  if (!element || value == null || value === "") return;
  element.value = String(value);
}

function refreshMaterializeLabels() {
  if (window.M && M.updateTextFields) M.updateTextFields();
}

const PROFILE_STORAGE_KEY = "self_manage_profile";
let localProfile = loadLocalProfile();

function loadLocalProfile() {
  try {
    const profile = JSON.parse(localStorage.getItem(PROFILE_STORAGE_KEY) || "null") || {};
    return {
      reading_mode: profile.reading_mode === "smooth" ? "smooth" : "steps",
      language: profile.language === "en" ? "en" : "he",
    };
  } catch (err) {
    console.warn("Could not read local profile", err);
    return { reading_mode: "steps", language: "he" };
  }
}

function speechLang() {
  return localProfile.language === "en" ? "en-US" : "he-IL";
}

function hasHebrew(text) {
  return /[\u0590-\u05ff]/.test(String(text || ""));
}

function phrase(key) {
  const he = {
    exerciseName: "שם התרגיל",
    notes: "הערות",
    measurement: "מדידה",
    instructions: "הנחיות לביצוע",
    step: "שלב",
    ready: "מוכן להתחיל",
    minute: "דקה",
    finished: "סיום. זמן כולל",
    saved: "נשמר. זמן כולל",
  };
  const en = {
    exerciseName: "Exercise name",
    notes: "Notes",
    measurement: "Measurement",
    instructions: "How to",
    step: "Step",
    ready: "Ready to begin",
    minute: "Minute",
    finished: "Finished. Total time",
    saved: "Saved. Total time",
  };
  return (localProfile.language === "en" ? en : he)[key] || key;
}

function pickVoice(lang) {
  if (!("speechSynthesis" in window)) return null;
  const voices = window.speechSynthesis.getVoices();
  return voices.find((voice) => voice.lang === lang)
    || voices.find((voice) => voice.lang && voice.lang.toLowerCase().startsWith(lang.slice(0, 2).toLowerCase()))
    || null;
}

function makeUtterance(text) {
  const u = new SpeechSynthesisUtterance(text);
  const lang = hasHebrew(text) ? "he-IL" : speechLang();
  u.lang = lang;
  u.voice = pickVoice(lang);
  u.rate = lang === "he-IL" ? 0.88 : 0.92;
  u.pitch = 1.0;
  return u;
}

function localizedExercise(ex) {
  const lang = localProfile.language || "he";
  const translated = ex.i18n && ex.i18n[lang] && typeof ex.i18n[lang] === "object" ? ex.i18n[lang] : {};
  return {
    ...ex,
    label: translated.label || ex.label,
    notes: translated.notes || ex.notes,
    how_to: Array.isArray(translated.how_to) && translated.how_to.length ? translated.how_to : ex.how_to,
    measurement: translated.measurement || ex.measurement,
    common_mistakes: Array.isArray(translated.common_mistakes) && translated.common_mistakes.length
      ? translated.common_mistakes
      : ex.common_mistakes,
  };
}

function speakSequence(lines, gapMs = 900, onDone = null, cancelFirst = true) {
  if (!canSpeakNow()) return;
  if (!("speechSynthesis" in window)) return;
  if (!Array.isArray(lines) || !lines.length) return;

  let i = 0;

  function next() {
    if (i >= lines.length) {
      if (typeof onDone === "function") onDone();
      return;
    }
    const text = String(lines[i] || "").trim();
    i += 1;

    if (!text) {
      next();
      return;
    }

    try {
      if (!canSpeakNow()) return;
      const u = makeUtterance(text);
      u.onend = () => setTimeout(next, gapMs);
      window.speechSynthesis.speak(u);
    } catch (_) {}
  }

  if (cancelFirst) window.speechSynthesis.cancel();
  next();
}

function buildExerciseIntro(title, notes, measurement, howTo) {
  const lines = [];

  if (title) lines.push(`התרגיל הוא ${title}`);
  if (notes && notes !== "—") lines.push(`הערות: ${notes}`);
  if (measurement && measurement !== "—") lines.push(`מדידה: ${measurement}`);

  if (Array.isArray(howTo) && howTo.length) {
    lines.push("הנחיות לביצוע.");
    howTo.forEach((step, idx) => {
      lines.push(`שלב ${idx + 1}. ${step}`);
    });
  }

  return lines;
}

function speakCurrentStep() {
  if (!steps.length) return;
  const txt = steps[stepIndex] || "";
  if (!txt) return;
  speak(`Step ${stepIndex + 1}. ${txt}`);
}


/* -----------------------------
   Speech
--------------------------------*/
let speechEnabled = true;
const SPEECH_LOCK_KEY = "self_manage_active_session_speaker";
const SPEECH_LOCK_TTL_MS = 15000;
const instanceId = `${Date.now()}-${Math.random().toString(36).slice(2)}`;
let ownsSpeechLock = false;
let speechLockTimer = null;
const ANNOUNCE_ELAPSED_MINUTES = false;

function readSpeechLock() {
  try {
    return JSON.parse(localStorage.getItem(SPEECH_LOCK_KEY) || "null") || null;
  } catch (_) {
    return null;
  }
}

function writeSpeechLock() {
  try {
    localStorage.setItem(SPEECH_LOCK_KEY, JSON.stringify({
      id: instanceId,
      ts: Date.now(),
      path: window.location.href,
    }));
  } catch (_) {}
}

function refreshSpeechLock() {
  const current = readSpeechLock();
  const stale = !current || !current.ts || Date.now() - Number(current.ts) > SPEECH_LOCK_TTL_MS;
  if (ownsSpeechLock || stale || current.id === instanceId) {
    ownsSpeechLock = true;
    writeSpeechLock();
  } else {
    ownsSpeechLock = false;
  }
}

function canSpeakNow() {
  refreshSpeechLock();
  return speechEnabled && ownsSpeechLock && document.visibilityState !== "hidden";
}

function startSpeechLock() {
  refreshSpeechLock();
  if (speechLockTimer) clearInterval(speechLockTimer);
  speechLockTimer = setInterval(refreshSpeechLock, 5000);

  window.addEventListener("storage", (ev) => {
    if (ev.key !== SPEECH_LOCK_KEY) return;
    const current = readSpeechLock();
    ownsSpeechLock = !current || current.id === instanceId;
  });

  window.addEventListener("beforeunload", () => {
    if (!ownsSpeechLock) return;
    const current = readSpeechLock();
    if (current && current.id === instanceId) {
      localStorage.removeItem(SPEECH_LOCK_KEY);
    }
  });

  document.addEventListener("visibilitychange", () => {
    const current = readSpeechLock();
    if (document.visibilityState === "hidden") {
      if (current && current.id === instanceId) {
        localStorage.removeItem(SPEECH_LOCK_KEY);
      }
      ownsSpeechLock = false;
      window.speechSynthesis?.cancel();
      return;
    }
    refreshSpeechLock();
  });
}

function speak(text) {
  try {
    if (!canSpeakNow()) return;
    if (!("speechSynthesis" in window)) return;

    const u = makeUtterance(text);

    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(u);
  } catch (_) {}
}

function speakTime(prefix, sec) {
  const mmss = fmtMMSS(sec);
  speak(`${prefix}. ${mmss}`);
}

function buildExerciseIntro(title, notes, measurement, howTo) {
  const lines = [];
  if (title) lines.push(`${phrase("exerciseName")}: ${title}`);
  if (notes && notes !== "-") lines.push(`${phrase("notes")}: ${notes}`);
  if (measurement && measurement !== "-") lines.push(`${phrase("measurement")}: ${measurement}`);
  if (Array.isArray(howTo) && howTo.length) lines.push(`${phrase("instructions")}.`);
  return lines;
}

function speakCurrentStep() {
  if (!steps.length) return;
  const txt = steps[stepIndex] || "";
  if (!txt) return;
  speak(`${phrase("step")} ${stepIndex + 1}. ${txt}`);
}

/* -----------------------------
   Timer
--------------------------------*/
let timerInterval = null;
let startedAtMs = null;
let elapsedSec = 0;
let lastSpokenMinute = 0;

function renderTimer() {
  const t = $id("timer");
  const e = $id("elapsed-sec");
  if (t) t.textContent = fmtMMSS(elapsedSec);
  if (e) e.textContent = String(elapsedSec);
}

function tick() {
  const now = Date.now();
  const delta = Math.floor((now - startedAtMs) / 1000);
  if (delta <= 0) return;

  elapsedSec += delta;
  startedAtMs = now;

  const currentMinute = Math.floor(elapsedSec / 60);
  if (ANNOUNCE_ELAPSED_MINUTES && currentMinute > lastSpokenMinute) {
    lastSpokenMinute = currentMinute;
    speakTime(phrase("minute"), elapsedSec);
  }

  renderTimer();
}

function startTimer() {
  if (timerInterval) return;
  startedAtMs = Date.now();
  timerInterval = setInterval(tick, 250);
  toast("Started", "teal");
}

function pauseTimer() {
  if (!timerInterval) return;
  clearInterval(timerInterval);
  timerInterval = null;
  startedAtMs = null;
  toast("Paused", "grey");
}

function stopTimer() {
  if (timerInterval) {
    clearInterval(timerInterval);
    timerInterval = null;
  }
  startedAtMs = null;

  speakTime(phrase("finished"), elapsedSec);

  elapsedSec = 0;
  lastSpokenMinute = 0;
  renderTimer();
  toast("Stopped", "red");
}

/* -----------------------------
   Breathing visual
--------------------------------*/
let breathEnabled = false;
let breathLoopTimer = null;
let breathState = "inhale";

function setBreathUI(state) {
  const wrap = $id("breath-wrap");
  const circle = $id("breath-circle");
  const label = $id("breath-label");
  if (!wrap || !circle || !label) return;

  label.textContent = state === "inhale" ? "Inhale" : "Exhale";
  circle.style.transform = state === "inhale" ? "scale(1.35)" : "scale(0.85)";
}

function stopBreathLoop() {
  if (breathLoopTimer) {
    clearTimeout(breathLoopTimer);
    breathLoopTimer = null;
  }
}

function startBreathLoop() {
  if (!breathEnabled) return;
  stopBreathLoop();

  const inhaleMs = 4000;
  const exhaleMs = 6000;

  const loop = () => {
    if (!breathEnabled) return;

    breathState = "inhale";
    setBreathUI("inhale");

    breathLoopTimer = setTimeout(() => {
      breathState = "exhale";
      setBreathUI("exhale");

      breathLoopTimer = setTimeout(() => {
        loop();
      }, exhaleMs);
    }, inhaleMs);
  };

  loop();
}

function setBreathModeFromTitle(title) {
  const t = String(title || "").toLowerCase();
  breathEnabled = t.includes("breath");

  const wrap = $id("breath-wrap");
  if (wrap) wrap.style.display = breathEnabled ? "" : "none";

  if (!breathEnabled) {
    stopBreathLoop();
  } else {
    setBreathUI("inhale");
  }
}

/* -----------------------------
   Stepper
--------------------------------*/
let steps = [];
let currentExerciseId = null;
let stepIndex = 0;

function renderStep() {
  const stepper = $id("stepper");
  const stepText = $id("step-text");
  if (!stepper || !stepText) return;

  if (!steps.length) {
    stepper.style.display = "none";
    return;
  }

  stepper.style.display = "";
  const total = steps.length;
  const txt = steps[stepIndex] || "";
  stepText.innerHTML = `<div><b>Step ${stepIndex + 1}/${total}</b></div><div style="margin-top:6px;">${escapeHtml(txt)}</div>`;

  const prev = $id("btn-prev");
  const next = $id("btn-next");
  if (prev) prev.disabled = stepIndex === 0;
  if (next) next.textContent = stepIndex === total - 1 ? "Done" : "Next";
}

function initStepper(howToArr) {
  steps = Array.isArray(howToArr) ? howToArr : [];
  stepIndex = 0;
  renderStep();
}

/* -----------------------------
   API
--------------------------------*/
async function fetchSession(planItemId) {
  const url = `/api/session/${encodeURIComponent(planItemId)}`;
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 12000);

  try {
    const res = await fetch(url, {
      cache: "no-store",
      signal: controller.signal,
    });

    if (!res.ok) {
      const body = await res.json().catch(async () => ({
        detail: await res.text().catch(() => `HTTP ${res.status}`),
      }));
      throw body;
    }

    return res.json();
  } catch (err) {
    if (err && err.name === "AbortError") {
      throw {
        detail:
          "Session request timed out. The page loaded, but Android did not get an answer from the session API.",
      };
    }
    throw err;
  } finally {
    window.clearTimeout(timeout);
  }
}

async function postLog(planItemId, payload) {
  const res = await fetch(`/api/session/${encodeURIComponent(planItemId)}/log`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw body;
  }
  return res.json();
}

/* -----------------------------
   Media
--------------------------------*/
let currentMediaItems = [];
let currentMediaIndex = 0;

function normalizeMediaItem(m) {
  if (!m) return null;
  return {
    id: m.id ?? null,
    type: (m.type || m.media_type || "media").toLowerCase(),
    title: m.title || "",
    url: normalizeMediaUrl(m),
    is_local: !!m.is_local,
  };
}

function normalizeMediaUrl(m) {
  const type = (m.type || m.media_type || "").toLowerCase();
  const value = String(m.url || "").trim();
  if (!value) return "";
  if (/^(https?:|data:|blob:)/i.test(value)) return value;
  if (value.startsWith(PATH_SLASH)) return selfLocalPath(value);
  if (/^static\//i.test(value)) return selfLocalPath(value);
  if (/^img\//i.test(value)) return selfLocalPath(`static/${value}`);
  if (type === "image" && /\.(png|jpe?g|gif|webp|svg)$/i.test(value)) {
    return selfLocalPath(`static/img/${value}`);
  }
  return selfLocalPath(`static/${value}`);
}

function isYouTube(url) {
  return /youtube\.com\/watch\?v=|youtu\.be\//i.test(url || "");
}

function youTubeEmbedUrl(url, autoplay = false) {
  const u = String(url || "");
  let id = "";

  if (u.includes("youtu.be/")) id = u.split("youtu.be/")[1]?.split(/[?&]/)[0] || "";
  else if (u.includes("watch?v=")) id = u.split("watch?v=")[1]?.split(/[?&]/)[0] || "";

  if (!id) return null;

  const ap = autoplay ? 1 : 0;
  return `https://www.youtube.com/embed/${encodeURIComponent(id)}?autoplay=${ap}&mute=1&playsinline=1&rel=0`;
}

function renderMedia(items) {
  const box = $id("media-panel");
  if (!box) return;

  currentMediaItems = Array.isArray(items) ? items : [];
  currentMediaIndex = 0;

  if (!currentMediaItems.length) {
    box.className = "media-panel-empty";
    box.innerHTML = "No media available.";
    return;
  }

  box.className = "";

  const m = currentMediaItems[0];
  const title = escapeHtml(m.title || m.type || "media");
  const url = m.url || "";
  const type = (m.type || "").toLowerCase();

  if (type === "image") {
    box.innerHTML = `
      <div class="media-card">
        <img src="${escapeHtml(url)}" alt="${title}">
        <div class="media-title">${title}</div>
      </div>
    `;
    return;
  }

  if (type === "video") {
    if (isYouTube(url)) {
      const embed = youTubeEmbedUrl(url, true) || url;
      box.innerHTML = `
        <div class="media-card">
          <iframe
            src="${escapeHtml(embed)}"
            allow="autoplay; encrypted-media; picture-in-picture"
            allowfullscreen
            loading="lazy"
            referrerpolicy="strict-origin-when-cross-origin">
          </iframe>
          <div class="media-title">${title}</div>
        </div>
      `;
      return;
    }

    box.innerHTML = `
      <div class="media-card">
        <video controls autoplay muted playsinline>
          <source src="${escapeHtml(url)}">
        </video>
        <div class="media-title">${title}</div>
      </div>
    `;
    return;
  }

  if (type === "audio") {
    box.innerHTML = `
      <div class="media-card" style="padding:16px;">
        <audio controls autoplay>
          <source src="${escapeHtml(url)}">
        </audio>
        <div class="media-title">${title}</div>
      </div>
    `;
    return;
  }

  box.innerHTML = `
    <div class="media-card" style="padding:16px;">
      <a href="${escapeHtml(url)}" target="_blank" rel="noopener">${title}</a>
    </div>
  `;
}

function fallbackMediaForKind(kind) {
  const safe = String(kind || "").toLowerCase();
  const urlByKind = {
    cognitive: "/static/img/bg_cognitive.png",
    physical: "/static/img/bg_physical.png",
    mental: "/static/img/spaced_recall_bg.png",
  };
  return {
    type: "image",
    title: "Exercise visual guide",
    url: urlByKind[safe] || "/static/img/workout_background.jpg",
    is_local: true,
  };
}

/* -----------------------------
   Render session
--------------------------------*/
async function renderSession(s) {
  const item = s.plan_item || s.item || s;
  const ex = localizedExercise(item.exercise || {});
  let mediaItems = (ex.media || []).map(normalizeMediaItem).filter(Boolean);
  if (!mediaItems.length) {
    mediaItems = [normalizeMediaItem(fallbackMediaForKind(item.kind || ex.kind))].filter(Boolean);
  }

  currentExerciseId = ex.id || null;

  const title = ex.label || ex.slug || "Exercise";
  const notes = ex.notes || "—";
  const measurement = ex.measurement || "—";
  const howTo = ex.how_to || [];
  const commonMistakes = ex.common_mistakes || [];
  const lastLog = s.last_log || {};

  setCardBgByKind(item.kind || ex.kind);

  const titleEl = $id("title");
  if (titleEl) titleEl.textContent = title;

  const notesEl = $id("notes");
  if (notesEl) notesEl.textContent = notes;

  const measEl = $id("measurement");
  if (measEl) measEl.textContent = measurement;

  const mistakesEl = $id("mistakes");
  if (mistakesEl) {
    mistakesEl.innerHTML = "";
    if (commonMistakes.length) {
      for (const m of commonMistakes) {
        const li = document.createElement("li");
        li.textContent = m;
        mistakesEl.appendChild(li);
      }
    } else {
      const li = document.createElement("li");
      li.className = "grey-text text-darken-1";
      li.textContent = "—";
      mistakesEl.appendChild(li);
    }
  }

  setFieldValue(
    "outcome-metric",
    String(lastLog.outcome_metric || ex.score?.prompt || ex.measurement || "").slice(0, 200),
  );
  setFieldValue("expected-direction", lastLog.expected_direction);
  setFieldValue("measurement-before", lastLog.measurement_before);
  setFieldValue("measurement-after", lastLog.measurement_after);
  setFieldValue("safety-feedback", lastLog.safety_feedback);
  setFieldValue("comment", lastLog.notes);

  const completed = $id("completed");
  if (completed) completed.checked = !!lastLog.completed;
  const safetyIssue = $id("safety-issue");
  if (safetyIssue) safetyIssue.checked = !!lastLog.safety_issue;
  const safetyWrap = $id("safety-feedback-wrap");
  if (safetyWrap) safetyWrap.style.display = safetyIssue?.checked ? "" : "none";
  refreshMaterializeLabels();

initStepper(howTo);
setBreathModeFromTitle(title);
renderMedia(mediaItems);

setTimeout(() => {
  const intro = buildExerciseIntro(title, notes, measurement, howTo);
  if (localProfile.reading_mode === "smooth" && howTo.length) {
    const stepLines = howTo.map((step, idx) => `${phrase("step")} ${idx + 1}. ${step}`);
    speakSequence(intro, 900, () => speakSequence(stepLines, 4000, null, false));
    return;
  }

  speakSequence(intro, 900, () => {
    if (howTo.length) speakCurrentStep();
  });
}, 400);

return;

// Clean guided flow:
// 1. title + notes
// 2. first step

setTimeout(() => {
  const intro = [];

  if (title) intro.push(`התרגיל הוא ${title}`);
  if (notes && notes !== "—") intro.push(`הערות: ${notes}`);

  speakSequence(intro);
}, 400);

if (howTo.length) {
  setTimeout(() => {
    speakCurrentStep();
  }, 2200); // after intro finishes
} 


}

/* -----------------------------
   Main
--------------------------------*/
async function main() {
  const planItemId = qs("plan_item_id");
  console.log("qs plan_item_id =", planItemId);
  setLoadStatus(`Opening session: ${planItemId || "missing plan_item_id"}`);

  if (!planItemId) {
    setLoadStatus("Missing plan_item_id in the link.");
    showError("Missing query param: plan_item_id");
    return;
  }

  const bStart = $id("btn-start");
  const bPause = $id("btn-pause");
  const bStop = $id("btn-stop");
  const bSave = $id("btn-save");
  const bPrev = $id("btn-prev");
  const bNext = $id("btn-next");
  const bEdit = $id("btn-edit");
  const safetyIssue = $id("safety-issue");

  if (bEdit) {
    bEdit.addEventListener("click", () => {
      if (!currentExerciseId) {
        toast("No exercise id", "red");
        return;
      }
      window.location.href =
        "/admin/exercises?exercise_id=" + encodeURIComponent(currentExerciseId);
    });
  }

  clearError();

  if (safetyIssue) {
    safetyIssue.addEventListener("change", () => {
      const wrap = $id("safety-feedback-wrap");
      if (wrap) wrap.style.display = safetyIssue.checked ? "" : "none";
      if (safetyIssue.checked) $id("safety-feedback")?.focus();
    });
  }

  if (bStart) bStart.addEventListener("click", () => {
  startTimer();
  if (breathEnabled) startBreathLoop();

  // start guidance on first interaction
  if (steps.length && localProfile.reading_mode !== "smooth") speakCurrentStep();
});

  if (bPause) bPause.addEventListener("click", () => {
    pauseTimer();
    stopBreathLoop();
  });

  if (bStop) bStop.addEventListener("click", () => {
    stopTimer();
    stopBreathLoop();
  });

  if (bPrev) bPrev.addEventListener("click", () => {
    if (!steps.length) return;
    stepIndex = Math.max(0, stepIndex - 1);
    renderStep();
    speakCurrentStep();
  });

  if (bNext) bNext.addEventListener("click", () => {
  if (!steps.length) return;
  if (stepIndex < steps.length - 1) {
    stepIndex += 1;
    renderStep();
    speakCurrentStep();
  } else {
    const stepper = $id("stepper");
    if (stepper) stepper.style.display = "none";
    speak(phrase("ready"));
    toast("Ready", "green");
  }
});

  if (bSave) bSave.addEventListener("click", async () => {
    try {
      const completed = !!$id("completed")?.checked;
      const comment = ($id("comment")?.value || "").trim() || null;
      const minutes = Math.max(1, Math.round(elapsedSec / 60));
      const measurementBefore = optionalNumber("measurement-before");
      const measurementAfter = optionalNumber("measurement-after");
      const hasBefore = measurementBefore !== null;
      const hasAfter = measurementAfter !== null;
      const outcomeMetric = ($id("outcome-metric")?.value || "").trim() || null;
      const expectedDirection = $id("expected-direction")?.value || null;
      const hasSafetyIssue = !!$id("safety-issue")?.checked;
      const safetyFeedback = ($id("safety-feedback")?.value || "").trim() || null;

      if (hasBefore !== hasAfter) {
        throw new Error("Enter both the before and after measurements.");
      }
      if (hasBefore && !outcomeMetric) {
        throw new Error("Enter what the measurement represents.");
      }
      if (hasBefore && !expectedDirection) {
        throw new Error("Select whether higher or lower is better.");
      }
      if (hasSafetyIssue && !safetyFeedback) {
        throw new Error("Describe the safety issue or warning sign.");
      }

      const payload = {
        completed,
        minutes,
        score_value: null,
        notes: comment,
        outcome_metric: outcomeMetric,
        expected_direction: expectedDirection,
        measurement_before: measurementBefore,
        measurement_after: measurementAfter,
        safety_issue: hasSafetyIssue,
        safety_feedback: safetyFeedback,
      };

      await postLog(planItemId, payload);
      speakTime(phrase("saved"), elapsedSec);
      toast("Saved", "green");
    } catch (e) {
      showError(e);
      toast("Save failed", "red");
    }
  });

  try {
    renderTimer();
    setLoadStatus(`Fetching session ${planItemId}...`);
    const session = await fetchSession(planItemId);
    setLoadStatus("Session loaded.");
    await renderSession(session);
  } catch (e) {
    setLoadStatus("Session failed to load.");
    showError(e);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  setLoadStatus("Page loaded. Starting session...");
  startSpeechLock();
  main().catch(showError);
});
