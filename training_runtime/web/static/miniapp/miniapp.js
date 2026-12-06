const tg = window.Telegram?.WebApp;
const $ = (id) => document.getElementById(id);
const state = {
  bootstrap: null,
  workout: null,
  index: 0,
  elapsed: 0,
  running: false,
  startedAt: 0,
  timer: null,
  spokenStep: -1,
  voiceEnabled: true,
  devUserId: null,
  breathingTimer: null,
  mediaKey: "",
  voiceRequestId: 0,
  audio: null,
  audioUrl: "",
};

const typeLabels = { cognitive: "קוגניטיבי", physical: "גופני", mental: "מנטלי", general: "תרגיל" };

function authPayload() {
  return { init_data: tg?.initData || "", dev_user_id: state.devUserId };
}

async function api(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.detail || `HTTP ${response.status}`);
  return payload;
}

function formatTime(seconds) {
  const safe = Math.max(0, Math.floor(seconds));
  return `${String(Math.floor(safe / 60)).padStart(2, "0")}:${String(safe % 60).padStart(2, "0")}`;
}

function exercise() { return state.workout?.exercises?.[state.index] || null; }

function stopVoice() {
  state.voiceRequestId += 1;
  speechSynthesis?.cancel();
  if (state.audio) {
    state.audio.pause();
    state.audio.src = "";
    state.audio = null;
  }
  if (state.audioUrl) {
    URL.revokeObjectURL(state.audioUrl);
    state.audioUrl = "";
  }
}

function browserSpeak(text, onEnd) {
  if (!("speechSynthesis" in window)) {
    onEnd?.();
    return;
  }
  speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "he-IL";
  utterance.rate = 0.88;
  const voices = speechSynthesis.getVoices();
  utterance.voice = voices.find((voice) =>
    voice.lang?.toLowerCase().startsWith("he") && /google|natural|premium/i.test(voice.name)
  ) || voices.find((voice) => voice.lang?.toLowerCase().startsWith("he")) || null;
  utterance.onend = () => onEnd?.();
  speechSynthesis.speak(utterance);
}

async function speak(text, onEnd) {
  if (!state.voiceEnabled || !text) {
    onEnd?.();
    return;
  }
  stopVoice();
  const requestId = state.voiceRequestId;
  try {
    const response = await fetch("/api/miniapp/tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...authPayload(), text }),
    });
    if (!response.ok) throw new Error(`TTS HTTP ${response.status}`);
    const blob = await response.blob();
    if (requestId !== state.voiceRequestId || !state.voiceEnabled) return;
    state.audioUrl = URL.createObjectURL(blob);
    const audio = new Audio(state.audioUrl);
    state.audio = audio;
    audio.onended = () => {
      if (requestId !== state.voiceRequestId) return;
      state.audio = null;
      URL.revokeObjectURL(state.audioUrl);
      state.audioUrl = "";
      onEnd?.();
    };
    audio.onerror = () => {
      if (requestId === state.voiceRequestId) browserSpeak(text, onEnd);
    };
    await audio.play();
  } catch (error) {
    if (requestId === state.voiceRequestId && state.voiceEnabled) browserSpeak(text, onEnd);
  }
}

function clearBreathing() {
  clearTimeout(state.breathingTimer);
  state.breathingTimer = null;
  $("breathing-orb").classList.add("hidden");
}

function breathingCycle() {
  const orb = $("breathing-orb");
  if (!state.running || exercise()?.interaction_kind !== "breathing") return;
  orb.classList.remove("hidden", "exhale");
  orb.classList.add("inhale");
  $("breathing-label").textContent = "שאיפה";
  speak("שאיפה");
  state.breathingTimer = setTimeout(() => {
    if (!state.running) return;
    orb.classList.remove("inhale");
    orb.classList.add("exhale");
    $("breathing-label").textContent = "נשיפה";
    speak("נשיפה");
    state.breathingTimer = setTimeout(breathingCycle, 6000);
  }, 4000);
}

function currentStep(ex) {
  const timeline = ex.timeline || [];
  let found = timeline[0] || { instruction: ex.instructions, media_index: 0 };
  let stepIndex = 0;
  timeline.forEach((step, index) => {
    if (state.elapsed >= Number(step.at_seconds || 0)) {
      found = step;
      stepIndex = index;
    }
  });
  return { ...found, stepIndex };
}

function showMedia(ex, mediaIndex = 0) {
  const media = ex.media?.[mediaIndex] || ex.media?.[0] || null;
  const nextKey = `${ex.id}:${mediaIndex}:${media?.type || "fallback"}:${media?.url || ""}:${ex.interaction_kind}`;
  if (state.mediaKey === nextKey) return;
  state.mediaKey = nextKey;

  const image = $("exercise-image");
  const video = $("exercise-video");
  const fallback = $("media-fallback");
  image.classList.add("hidden");
  video.classList.add("hidden");
  fallback.classList.add("hidden");
  $("breathing-orb").classList.add("hidden");

  if (media) {
    if (media.type === "video") {
      video.src = media.url;
      video.classList.remove("hidden");
    } else {
      image.src = media.url;
      image.alt = media.title || `הדגמה: ${ex.title}`;
      image.classList.remove("hidden");
    }
    return;
  }
  if (ex.interaction_kind === "breathing") {
    $("breathing-orb").classList.remove("hidden");
    return;
  }
  fallback.textContent = ex.type === "physical" ? "🤸" : ex.type === "mental" ? "🌿" : "🧠";
  fallback.classList.remove("hidden");
}

function renderExercise({ announce = true } = {}) {
  const ex = exercise();
  if (!ex) return finishWorkout();
  clearBreathing();
  state.elapsed = 0;
  state.spokenStep = -1;
  $("exercise-counter").textContent = `תרגיל ${state.index + 1} מתוך ${state.workout.exercises.length}`;
  $("progress-fill").style.width = `${(state.index / state.workout.exercises.length) * 100}%`;
  $("exercise-type").textContent = typeLabels[ex.type] || ex.type;
  $("exercise-title").textContent = ex.title;
  const firstStep = currentStep(ex);
  $("instruction").textContent = firstStep.instruction || ex.instructions || "הקשב להנחיה הקולית.";
  $("step-label").textContent = `שלב 1 מתוך ${Math.max(1, ex.timeline?.length || 1)}`;
  $("safety").textContent = ex.safety || "";
  $("safety").classList.toggle("hidden", !ex.safety);
  $("voice-answer").classList.toggle("hidden", ex.interaction_kind !== "memory");
  $("timer").textContent = formatTime(firstStep.duration_seconds || ex.duration_seconds);
  $("overall-time").textContent = `סה״כ ${formatTime(ex.duration_seconds)}`;
  $("timer-fill").style.width = "0%";
  $("play-pause").textContent = "התחלה";
  showMedia(ex, 0);
  if (announce) speak(`${ex.title}. ${ex.instructions}`);
}

function updateFrame() {
  const ex = exercise();
  if (!ex) return;
  const overallRemaining = Math.max(0, ex.duration_seconds - state.elapsed);
  const step = currentStep(ex);
  const stepDuration = Math.max(1, Number(step.duration_seconds || ex.duration_seconds));
  const stepElapsed = Math.max(0, state.elapsed - Number(step.at_seconds || 0));
  const stepRemaining = Math.max(0, stepDuration - stepElapsed);
  $("timer").textContent = formatTime(stepRemaining);
  $("overall-time").textContent = `נותרו ${formatTime(overallRemaining)}`;
  $("timer-fill").style.width = `${Math.min(100, (stepElapsed / stepDuration) * 100)}%`;
  $("step-label").textContent = `שלב ${step.stepIndex + 1} מתוך ${Math.max(1, ex.timeline?.length || 1)}`;
  $("instruction").textContent = step.instruction || ex.instructions;
  showMedia(ex, step.media_index || 0);
  if (state.running && step.stepIndex !== state.spokenStep) {
    state.spokenStep = step.stepIndex;
    speak(step.instruction);
  }
  if (state.elapsed >= ex.duration_seconds) completeExercise("completed");
}

function start() {
  if (state.running) return;
  state.running = true;
  state.startedAt = Date.now() - state.elapsed * 1000;
  $("play-pause").textContent = "עצירה";
  record("started");
  if (exercise()?.interaction_kind === "breathing") breathingCycle();
  state.timer = setInterval(() => {
    state.elapsed = Math.floor((Date.now() - state.startedAt) / 1000);
    updateFrame();
  }, 250);
}

function pause() {
  state.running = false;
  clearInterval(state.timer);
  state.timer = null;
  clearBreathing();
  stopVoice();
  $("play-pause").textContent = "המשך";
  record("paused");
}

function togglePlay() { state.running ? pause() : start(); }

async function record(eventType, result = {}) {
  const ex = exercise();
  if (!ex || !state.workout) return;
  try {
    await api("/api/miniapp/progress", {
      ...authPayload(),
      workout_date: state.workout.date,
      exercise_id: ex.id,
      event_type: eventType,
      elapsed_seconds: state.elapsed,
      result,
    });
  } catch (error) {
    console.warn("Progress was not saved", error);
  }
}

function completeExercise(eventType) {
  if (state.running) pause();
  record(eventType);
  state.index += 1;
  if (state.index >= state.workout.exercises.length) finishWorkout();
  else renderExercise();
}

function previous() {
  if (state.running) pause();
  if (state.index > 0) state.index -= 1;
  renderExercise();
}

function finishWorkout() {
  if (state.running) pause();
  $("workout").classList.add("hidden");
  $("complete").classList.remove("hidden");
  $("complete-summary").textContent = `סיימת ${state.workout.exercises.length} תרגילים. ההתקדמות נשמרה בחשבון שלך.`;
  tg?.HapticFeedback?.notificationOccurred("success");
}

function voiceAnswer() {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!Recognition) {
    $("transcript").textContent = "זיהוי דיבור אינו זמין בדפדפן הזה. אפשר להמשיך ללא תשובה קולית.";
    return;
  }
  const recognition = new Recognition();
  recognition.lang = "he-IL";
  recognition.interimResults = false;
  recognition.onstart = () => { $("transcript").textContent = "מקשיבה…"; };
  recognition.onerror = (event) => { $("transcript").textContent = `לא הצלחתי לשמוע (${event.error}).`; };
  recognition.onresult = (event) => {
    const text = event.results[0][0].transcript;
    $("transcript").textContent = text;
    record("voice_answer", { transcript: text });
    speak("התשובה נשמרה. אפשר להמשיך.");
  };
  recognition.start();
}

function enterFullscreen() {
  tg?.expand?.();
  try {
    if (tg?.requestFullscreen) {
      tg.requestFullscreen();
      return;
    }
  } catch (error) {
    console.warn("Telegram fullscreen was not available", error);
  }
  document.documentElement.requestFullscreen?.().catch?.(() => {});
}

async function shareApp() {
  const botUrl = "https://t.me/DailyTrainingMBot";
  const text = "המאמנת היומית – אימון אישי, משימות וניהול היום. פתחו את הבוט ולחצו על כפתור התפריט להתחלת האימון.";
  const telegramShareUrl = `https://t.me/share/url?url=${encodeURIComponent(botUrl)}&text=${encodeURIComponent(text)}`;
  if (tg?.openTelegramLink) {
    tg.openTelegramLink(telegramShareUrl);
    return;
  }
  if (navigator.share) {
    await navigator.share({ title: "המאמנת היומית", text, url: botUrl }).catch(() => {});
    return;
  }
  await navigator.clipboard?.writeText(`${text}\n${botUrl}`);
}

function renderDashboardSection(name, section = {}) {
  const container = $(`dashboard-${name}`);
  container.replaceChildren();
  if (section.status !== "ok") {
    const message = document.createElement("p");
    message.textContent = section.message || "לא זמין כרגע";
    container.append(message);
    return;
  }
  const items = Array.isArray(section.items) ? section.items : [];
  if (!items.length) {
    const empty = document.createElement("p");
    empty.textContent = "אין פריטים פתוחים";
    container.append(empty);
    return;
  }
  items.forEach((item) => {
    const row = document.createElement(item.url ? "a" : "div");
    row.className = "dashboard-item";
    if (item.url) {
      row.href = item.url;
      row.target = "_blank";
      row.rel = "noopener noreferrer";
    }
    const title = document.createElement("strong");
    title.textContent = item.title || "ללא כותרת";
    const meta = document.createElement("span");
    meta.textContent = [item.meta, item.due].filter(Boolean).join(" · ");
    row.append(title, meta);
    container.append(row);
  });
}

async function loadDashboard(force = false) {
  try {
    const payload = await api("/api/miniapp/dashboard", { ...authPayload(), force });
    ["trello", "mail", "calendar", "tasks"].forEach((name) =>
      renderDashboardSection(name, payload.sections?.[name])
    );
    $("daily-hub").classList.remove("hidden");
  } catch (error) {
    if (error.message !== "dashboard_not_authorized") console.warn("Dashboard unavailable", error);
  }
}

async function bootstrap(devUserId = null) {
  state.devUserId = devUserId;
  try {
    const payload = await api("/api/miniapp/bootstrap", authPayload());
    state.bootstrap = payload;
    state.workout = payload.workout;
    $("loading").classList.add("hidden");
    $("auth-error").classList.add("hidden");
    $("workout").classList.remove("hidden");
    $("workout-name").textContent = payload.workout.workout_name;
    renderExercise();
    loadDashboard();
    tg?.ready();
    tg?.expand();
    try { tg?.requestFullscreen?.(); } catch (error) { console.debug("Fullscreen needs a tap", error); }
  } catch (error) {
    $("loading").classList.add("hidden");
    $("auth-error").classList.remove("hidden");
    $("auth-error-text").textContent = error.message;
    const capabilities = await fetch("/api/miniapp/capabilities").then((r) => r.json()).catch(() => ({}));
    $("dev-entry").classList.toggle("hidden", !capabilities.dev_mode);
  }
}

$("play-pause").addEventListener("click", togglePlay);
$("skip").addEventListener("click", () => completeExercise("skipped"));
$("previous").addEventListener("click", previous);
$("microphone").addEventListener("click", voiceAnswer);
$("dashboard-refresh").addEventListener("click", (event) => {
  event.preventDefault();
  event.stopPropagation();
  loadDashboard(true);
});
$("voice-toggle").addEventListener("click", () => {
  state.voiceEnabled = !state.voiceEnabled;
  $("voice-toggle").textContent = state.voiceEnabled ? "🔊 קול פעיל" : "🔇 קול כבוי";
  $("voice-toggle").setAttribute("aria-pressed", String(state.voiceEnabled));
  if (!state.voiceEnabled) stopVoice();
});
$("restart").addEventListener("click", () => {
  state.index = 0;
  $("complete").classList.add("hidden");
  $("workout").classList.remove("hidden");
  renderExercise();
});
$("close-app").addEventListener("click", () => tg?.close?.());
$("fullscreen-app").addEventListener("click", enterFullscreen);
$("share-app").addEventListener("click", shareApp);
$("dev-entry").addEventListener("click", () => bootstrap("local-preview"));

tg?.setHeaderColor?.("#eef6f2");
tg?.setBackgroundColor?.("#eef6f2");
bootstrap();
