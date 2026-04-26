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

function setCardBgBySlug(slug){
  const card = document.querySelector(".exercise-card");
  if (!card) return;
  const safe = (slug || "").toLowerCase().replace(/[^a-z0-9_\\-]/g,"");
  // convention: /static/img/bg_<slug>.png
  card.style.setProperty("--card-bg", `url("/static/img/bg_${safe}.png")`);
}

function isEmptyObject(x) {
  return x && typeof x === "object" && !Array.isArray(x) && Object.keys(x).length === 0;
}

function showError(obj) {
  // אל תציג כלום על {} / null / undefined / ""
  if (obj == null) return;
  if (typeof obj === "string" && obj.trim() === "") return;
  if (isEmptyObject(obj)) return;

  console.error(obj);

  const err = $id("error");
  const txt = $id("error-text");
  if (!err || !txt) return;

  err.style.display = "block";

  // אם זה Error אמיתי – קח message/stack
  if (obj instanceof Error) {
    txt.textContent = obj.stack || obj.message || String(obj);
    return;
  }

  // אם יש detail מ-FastAPI
  if (obj && typeof obj === "object" && "detail" in obj) {
    txt.textContent = typeof obj.detail === "string" ? obj.detail : JSON.stringify(obj.detail, null, 2);
    return;
  }

  txt.textContent = (typeof obj === "string") ? obj : JSON.stringify(obj, null, 2);
}

function clearError() {
  const err = $id("error");
  const txt = $id("error-text");
  if (err) err.style.display = "none";
  if (txt) txt.textContent = "";
}

async function updateExercise(id, data){
  await fetch(`/api/exercises/${id}`,{
    method:"PUT",
    headers:{ "Content-Type":"application/json"},
    body: JSON.stringify(data)
  });
}

function toast(msg, cls = "teal") {
  if (window.M && M.toast) M.toast({ html: msg, classes: cls });
}

function fmtMMSS(totalSec) {
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  return String(m).padStart(2, "0") + ":" + String(s).padStart(2, "0");
}

/* -----------------------------
   Speech (minute announcements)
--------------------------------*/
let speechEnabled = true;

function speak(text) {
  try {
    if (!speechEnabled) return;
    if (!("speechSynthesis" in window)) return;

    const u = new SpeechSynthesisUtterance(text);
    u.lang = "en-US"; // אם תרצה עברית: "he-IL"
    u.rate = 1.0;
    u.pitch = 1.0;
    window.speechSynthesis.cancel(); // שלא יצטבר
    window.speechSynthesis.speak(u);
  } catch (_) {
    // אל תקרוס
  }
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

  // כל דקה בדיוק: הודעה קולית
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
  timerInterval = setInterval(tick, 250); // רזולוציה טובה, דלתא מחושב בשניות
  toast("Started", "teal");
  // אם מתחילים מחדש אחרי pause, לא להכריז מיד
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

  // הכרזת סיום
  speakTime("Finished. Total time", elapsedSec);

  elapsedSec = 0;
  lastSpokenMinute = 0;
  renderTimer();
  toast("Stopped", "red");
}

/* -----------------------------
   Breathing visual (only if title contains 'breath')
--------------------------------*/
let breathEnabled = false;
let breathLoopTimer = null; // setTimeout chain
let breathState = "inhale"; // inhale/exhale

function setBreathUI(state) {
  const wrap = $id("breath-wrap");
  const circle = $id("breath-circle");
  const label = $id("breath-label");
  if (!wrap || !circle || !label) return;

  label.textContent = (state === "inhale") ? "Inhale" : "Exhale";
  circle.style.transform = (state === "inhale") ? "scale(1.35)" : "scale(0.85)";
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

  // קצב פשוט: 4 שניות שאיפה, 6 שניות נשיפה (אפשר לשנות)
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
    // לא מתחילים לופ עד שהטיימר מתחיל (נחבר לכפתור START)
    setBreathUI("inhale");
  }
}

/* -----------------------------
   Stepper for how_to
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
  if (prev) prev.disabled = (stepIndex === 0);
  if (next) next.textContent = (stepIndex === total - 1) ? "Done" : "Next";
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


let currentMediaItems = [];
let currentMediaIndex = 0;

function normalizeMediaItem(m) {
  if (!m) return null;
  return {
    id: m.id ?? null,
    type: (m.type || m.media_type || "media").toLowerCase(),
    title: m.title || "",
    url: m.url || "",
    is_local: !!m.is_local,
  };
}










function isSafeUrl(url) {
  // allow http(s) and same-origin paths like /static/...
  return /^https?:\/\//i.test(url) || url.startsWith("/");
}
function isYouTube(url) {
     return /youtube\.com\/watch\?v=|youtu\.be\//i.test(url || "");
   }




function renderMedia(exercise) {
  const wrap = $id("media-wrap");
  const player = $id("media-player");
  const thumbs = $id("media-thumbs");
  if (!wrap || !player || !thumbs) return;

  const raw = exercise?.media || [];
  const items = Array.isArray(raw) ? raw.map(normalizeMediaItem).filter(x => x.url) : [];

  if (!items.length) {
    wrap.style.display = "none";
    player.innerHTML = "";
    thumbs.innerHTML = "";
    return;
  }

  wrap.style.display = "";
  player.innerHTML = "";
  thumbs.innerHTML = "";

  const playItem = (it) => {
    if (!isSafeUrl(it.url)) {
      player.innerHTML = `<div class="red-text">Blocked media URL</div>`;
      return;
    }

    // YouTube: use iframe embed if link is youtube
    //const isYouTube = /youtube\.com|youtu\.be/i.test(it.url);
 
    



    if (it.type === "video") {
      if (isYouTube) {
        // naive embed conversion:
        let embedUrl = it.url;
        // youtu.be/<id> -> youtube embed
        const m1 = it.url.match(/youtu\.be\/([A-Za-z0-9_\-]+)/);
        const m2 = it.url.match(/[?&]v=([A-Za-z0-9_\-]+)/);
        const vid = (m1 && m1[1]) || (m2 && m2[1]);
        if (vid) embedUrl = `https://www.youtube.com/embed/${vid}?autoplay=1&mute=1`;

        player.innerHTML = `
          <div style="position:relative; padding-top:56.25%;">
            <iframe
              src="${escapeHtml(embedUrl)}"
              style="position:absolute; top:0; left:0; width:100%; height:100%; border:0;"
              allow="autoplay; encrypted-media"
              allowfullscreen
            ></iframe>
          </div>
          ${it.title ? `<div class="grey-text" style="margin-top:6px;">${escapeHtml(it.title)}</div>` : ""}
        `;
      } else {
        player.innerHTML = `
          <video controls autoplay muted playsinline style="width:100%; border-radius:12px;">
            <source src="${escapeHtml(it.url)}">
          </video>
          ${it.title ? `<div class="grey-text" style="margin-top:6px;">${escapeHtml(it.title)}</div>` : ""}
        `;
      }
      return;
    }

    if (it.type === "audio") {
      player.innerHTML = `
        <audio controls autoplay style="width:100%;">
          <source src="${escapeHtml(it.url)}">
        </audio>
        ${it.title ? `<div class="grey-text" style="margin-top:6px;">${escapeHtml(it.title)}</div>` : ""}
      `;
      return;
    }

    // image default
    player.innerHTML = `
      <img src="${escapeHtml(it.url)}" alt="${escapeHtml(it.title || "image")}" style="width:100%; border-radius:12px;" />
      ${it.title ? `<div class="grey-text" style="margin-top:6px;">${escapeHtml(it.title)}</div>` : ""}
    `;
  };

  // Autoplay/show first item on page entry
  playItem(items[0]);

  // Replay/select UI (buttons)
  thumbs.innerHTML = items.map((it, idx) => `
    <button class="btn-flat teal-text" data-media-idx="${idx}" style="padding:0 10px;">
      ${escapeHtml(it.type || "media")}${it.title ? ": " + escapeHtml(it.title) : ""}
    </button>
  `).join("");

  thumbs.querySelectorAll("[data-media-idx]").forEach(btn => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.getAttribute("data-media-idx"));
      const it = items[idx];
      if (it) playItem(it);
    });
  });
}




/* -----------------------------
   Render session
--------------------------------*/
async function renderSession(s) {
  const item = s.plan_item || s.item || s;
  const ex = item.exercise || {};
  //const mediaItems = Array.isArray(ex.media) ? ex.media : [];
  const mediaItems = (ex.media || []).map(normalizeMediaItem).filter(Boolean);
  currentExerciseId = ex.id || null;

  const title = ex.label || ex.slug || "Exercise";
  const notes = ex.notes || "—";
  const measurement = ex.measurement || "—";
  const howTo = ex.how_to || [];
  const commonMistakes = ex.common_mistakes || [];

  setCardBgBySlug(ex.slug);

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
   // media from /api/session/{plan_item_id}
 

  renderMediaList(mediaItems);
  renderMediaPlayer(mediaItems.length ? mediaItems[0] : null, true); // ✅ autoplay on enter

  const replayBtn = $id("btn-media-replay");
  if (replayBtn) replayBtn.onclick = replayCurrentMedia;





  initStepper(howTo);
  setBreathModeFromTitle(title);
  renderMediaArea(media);



  // ---------- MEDIA RENDER (single source of truth) ----------
function youTubeEmbedUrl(url, autoplay = false) {
  const u = String(url || "");
  let id = "";
  if (u.includes("youtu.be/")) id = u.split("youtu.be/")[1]?.split(/[?&]/)[0] || "";
  else if (u.includes("watch?v=")) id = u.split("watch?v=")[1]?.split(/[?&]/)[0] || "";
  if (!id) return null;

  const ap = autoplay ? 1 : 0;
  return `https://www.youtube.com/embed/${encodeURIComponent(id)}?autoplay=${ap}&mute=1&playsinline=1&rel=0`;
}



  


  function guessType(m) {
    const t = String(m?.type || m?.media_type || "").toLowerCase();
    if (t) return t;
    const url = String(m?.url || "").toLowerCase();
    if (/youtu\.be|youtube\.com/.test(url)) return "video";
    if (/\.(png|jpg|jpeg|gif|webp)$/.test(url)) return "image";
    if (/\.(mp3|wav|ogg)$/.test(url)) return "audio";
    if (/\.(mp4|webm)$/.test(url)) return "video";
    return "unknown";
  }

  function renderMediaPlayer(item, autoplay = true) {
    const wrap = $id("media-wrap");
    const titleEl = $id("media-title");
    const player = $id("media-player");
    const replayBtn = $id("btn-media-replay");
    if (!wrap || !player || !titleEl) return;

    if (!item) {
      wrap.style.display = "none";
      player.innerHTML = "";
      titleEl.textContent = "";
      if (replayBtn) replayBtn.style.display = "none";
      currentMediaItem = null;
      return;
    }
  
    wrap.style.display = "";
  currentMediaItem = item;

  titleEl.textContent = item.title ? item.title : `${item.type || "media"}`;

  player.innerHTML = "";

  if (item.type === "image") {
    const img = document.createElement("img");
    img.src = item.url;
    img.alt = item.title || "image";
    player.appendChild(img);

    if (replayBtn) replayBtn.style.display = "none";
    return;
  }

  if (item.type === "video") {
    if (isYouTube(item.url)) {
      const iframe = document.createElement("iframe");
      iframe.src = youTubeEmbedUrl(item.url, autoplay) || item.url;
      iframe.allow = "autoplay; encrypted-media; picture-in-picture";
      iframe.allowFullscreen = true;
      iframe.style.height = "240px";
      player.appendChild(iframe);
    } else {
      const v = document.createElement("video");
      v.src = item.url;
      v.controls = true;
      v.playsInline = true;
      if (autoplay) {
        v.autoplay = true;
        v.muted = true; // autoplay policy
      }
      player.appendChild(v);
    }
    if (replayBtn) replayBtn.style.display = "";
    return;
  }

  if (item.type === "audio") {
    const a = document.createElement("audio");
    a.src = item.url;
    a.controls = true;
    if (autoplay) a.autoplay = true;
    player.appendChild(a);

    if (replayBtn) replayBtn.style.display = "";
    return;
  }

  // fallback: link
  const link = document.createElement("a");
  link.href = item.url;
  link.target = "_blank";
  link.textContent = item.url;
  player.appendChild(link);
  if (replayBtn) replayBtn.style.display = "none";
}
  







/////////////////

function renderMediaList(items) {
  const list = $id("media-list");
  if (!list) return;

  if (!items || !items.length) {
    list.innerHTML = "";
    return;
  }

  list.innerHTML = items.map((m, idx) => {
    const label = `${m.type}${m.title ? ": " + m.title : ""}`;
    return `<button class="btn grey lighten-3 black-text" type="button" data-media-idx="${idx}">
      ${escapeHtml(label)}
    </button>`;
  }).join("");

  list.querySelectorAll("[data-media-idx]").forEach(btn => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.getAttribute("data-media-idx"));
      currentMediaIndex = idx;
      renderMediaPlayer(currentMediaItems[currentMediaIndex], false);
    });
  });
}




////////////////////


  

  // ---- apply media to UI ----
  if (!mediaItems.length) {
    renderMediaPlayer(null);
    renderMediaList([], () => {});
  } else {
    let current = mediaItems[0];

    // autoplay on enter
    renderMediaPlayer(current, true);

    // replay button
    const replayBtn = $id("btn-media-replay");
    if (replayBtn) {
      replayBtn.onclick = () => renderMediaPlayer(current, true);
    }

    // chooser
    renderMediaList(mediaItems, (picked) => {
      current = picked;
      renderMediaPlayer(current, true);
    });
  }
}










async function fetchExerciseMedia(exerciseId) {
  const res = await fetch(`/api/exercises/${encodeURIComponent(exerciseId)}/media`);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw body;
  }
  return res.json();
}

function renderMedia(mediaJson) {
  const wrap = $id("media");
  if (!wrap) return;

  // API should return an array, but PowerShell shows {value:[], Count:n}
  const items = Array.isArray(mediaJson) ? mediaJson : (mediaJson?.value || []);

  if (!items.length) {
    wrap.innerHTML = `<div class="grey-text text-darken-1">—</div>`;
    return;
  }

  const rows = items.map(m => {
    const title = escapeHtml(m.title || m.media_type || "media");
    const url = escapeHtml(m.url || "");
    const isLocal = m.is_local ? " (local)" : "";
    const type = escapeHtml(m.media_type || "");

    // simple preview: link + (optional) embedded video/image when possible
    let preview = "";
    if (type === "image") {
      preview = `<div style="margin-top:8px;"><img src="${url}" style="max-width:100%;border-radius:10px;" /></div>`;
    } else if (type === "video") {
      // don’t try to embed youtube blindly; just link
      preview = "";
    } else if (type === "audio") {
      preview = `<div style="margin-top:8px;"><audio controls src="${url}" style="width:100%;"></audio></div>`;
    }

    return `
      <div class="card-panel" style="margin:8px 0; padding:10px;">
        <div><b>${title}</b> <span class="grey-text text-darken-1">(${type}${isLocal})</span></div>
        <div style="margin-top:6px;">
          <a href="${url}" target="_blank" rel="noopener">Open</a>
        </div>
        ${preview}
      </div>
    `;
  });

  wrap.innerHTML = rows.join("\n");
}

/* -----------------------------
   Main
--------------------------------*/

async function main() {
  //await initEditSection();
  const planItemId = qs("plan_item_id");
  console.log("qs plan_item_id =", planItemId);

  if (!planItemId) {
    showError("Missing query param: plan_item_id");
    return;
  }
  const bReplay = $id("btn-media-replay");
  if (bReplay) bReplay.addEventListener("click", replayCurrentMedia);
  // Hook buttons
  const bStart = $id("btn-start");
  const bPause = $id("btn-pause");
  const bStop  = $id("btn-stop");
  const bSave  = $id("btn-save");
  const bPrev  = $id("btn-prev");
  const bNext  = $id("btn-next");
   const bEdit = $id("btn-edit");
  if (bEdit) {
    bEdit.addEventListener("click", () => {
      if (!currentExerciseId) {
        toast("No exercise id", "red");
        return;
      }
      window.location.href =
        "/static/admin_exercises.html?exercise_id=" + encodeURIComponent(currentExerciseId);
    });
  }
  
  clearError();

  if (bStart) bStart.addEventListener("click", () => {
    startTimer();
    if (breathEnabled) startBreathLoop();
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
  });

  if (bNext) bNext.addEventListener("click", () => {
    if (!steps.length) return;
    if (stepIndex < steps.length - 1) {
      stepIndex += 1;
      renderStep();
    } else {
      const stepper = $id("stepper");
      if (stepper) stepper.style.display = "none";
      toast("Ready", "green");
    }
  });


  


  if (bSave) bSave.addEventListener("click", async () => {
    try {
      const completed = !!$id("completed")?.checked;
      const comment = ($id("comment")?.value || "").trim() || null;
      minutes = Math.max(1, Math.round(elapsedSec/60))
      const payload = {
        completed,
        minutes: minutes,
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

  // Initial render
  try {
    renderTimer();
    const session = await fetchSession(planItemId);
    await  renderSession(session);
  } catch (e) {
    showError(e);
  }
}
function replayCurrentMedia() {
  if (!currentMediaItems.length) return;
  renderMediaPlayer(currentMediaItems[currentMediaIndex], true);
}
document.addEventListener("DOMContentLoaded", () => {
  main().catch(showError);
});
