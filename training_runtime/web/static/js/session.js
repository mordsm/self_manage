console.log("session.js loaded");

function qs(name) {
  return new URLSearchParams(window.location.search).get(name);
}

function $id(id) {
  return document.getElementById(id);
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

function toast(msg, cls = "teal") {
  if (window.M && M.toast) M.toast({ html: msg, classes: cls });
}

function fmtMMSS(totalSec) {
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  return String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
}



function speakSequence(lines, gapMs = 900) {
  if (!Array.isArray(lines) || !lines.length) return;

  let i = 0;

  function next() {
    if (i >= lines.length) return;
    const text = String(lines[i] || "").trim();
    i += 1;

    if (!text) {
      next();
      return;
    }

    try {
      const u = new SpeechSynthesisUtterance(text);
      u.lang = "he-IL";
      u.rate = 0.95;
      u.pitch = 1.0;
      u.onend = () => setTimeout(next, gapMs);
      window.speechSynthesis.speak(u);
    } catch (_) {}
  }

  window.speechSynthesis.cancel();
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

function speak(text) {
  try {
    if (!speechEnabled) return;
    if (!("speechSynthesis" in window)) return;

    const u = new SpeechSynthesisUtterance(text);
    u.lang = "he-IL";   // FIX
    u.rate = 0.95;
    u.pitch = 1.0;

    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(u);
  } catch (_) {}
}

function speakTime(prefix, sec) {
  const mmss = fmtMMSS(sec);
  speak(`${prefix}. ${mmss}`);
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
  if (currentMinute > lastSpokenMinute) {
    lastSpokenMinute = currentMinute;
    speakTime("Minute", elapsedSec);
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

  speakTime("Finished. Total time", elapsedSec);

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
  const res = await fetch(`/api/session/${encodeURIComponent(planItemId)}`);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw body;
  }
  return res.json();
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
  if (/^(https?:|data:|blob:|\/)/i.test(value)) return value;
  if (/^static\//i.test(value)) return `/${value}`;
  if (/^img\//i.test(value)) return `/static/${value}`;
  if (type === "image" && /\.(png|jpe?g|gif|webp|svg)$/i.test(value)) {
    return `/static/img/${value}`;
  }
  return `/static/${value}`;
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

/* -----------------------------
   Render session
--------------------------------*/
async function renderSession(s) {
  const item = s.plan_item || s.item || s;
  const ex = item.exercise || {};
  const mediaItems = (ex.media || []).map(normalizeMediaItem).filter(Boolean);

  currentExerciseId = ex.id || null;

  const title = ex.label || ex.slug || "Exercise";
  const notes = ex.notes || "—";
  const measurement = ex.measurement || "—";
  const howTo = ex.how_to || [];
  const commonMistakes = ex.common_mistakes || [];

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

  
   initStepper(howTo);
setBreathModeFromTitle(title);
renderMedia(mediaItems);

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

  if (!planItemId) {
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

 if (bStart) bStart.addEventListener("click", () => {
  startTimer();
  if (breathEnabled) startBreathLoop();

  // start guidance on first interaction
  if (steps.length) speakCurrentStep();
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
    speak("Ready to begin");
    toast("Ready", "green");
  }
});

  if (bSave) bSave.addEventListener("click", async () => {
    try {
      const completed = !!$id("completed")?.checked;
      const comment = ($id("comment")?.value || "").trim() || null;
      const minutes = Math.max(1, Math.round(elapsedSec / 60));

      const payload = {
        completed,
        minutes,
        score_value: null,
        comment,
      };

      await postLog(planItemId, payload);
      speakTime("Saved. Total time", elapsedSec);
      toast("Saved", "green");
    } catch (e) {
      showError(e);
      toast("Save failed", "red");
    }
  });

  try {
    renderTimer();
    const session = await fetchSession(planItemId);
    await renderSession(session);
  } catch (e) {
    showError(e);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  main().catch(showError);
});
