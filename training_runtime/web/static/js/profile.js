const SUBJECTS = ["cognitive", "mental", "physical"];
const PROFILE_STORAGE_KEY = "self_manage_profile";

const DEFAULT_PROFILE = {
  difficulty_level: 10,
  excluded_kinds: [],
  excluded_domains: [],
  reading_mode: "steps",
  language: "he",
};

function titleCase(value) {
  return String(value || "")
    .replaceAll("-", " ")
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

async function api(path, opts) {
  const res = await fetch(path, opts);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw body;
  return body;
}

function normalizeProfile(profile) {
  const data = profile || {};
  const difficulty = Math.max(1, Math.min(10, Number(data.difficulty_level || 10)));
  return {
    difficulty_level: difficulty,
    excluded_kinds: Array.isArray(data.excluded_kinds) ? data.excluded_kinds : [],
    excluded_domains: Array.isArray(data.excluded_domains) ? data.excluded_domains : [],
    reading_mode: data.reading_mode === "smooth" ? "smooth" : "steps",
    language: data.language === "en" ? "en" : "he",
  };
}

function loadLocalProfile() {
  try {
    return normalizeProfile(JSON.parse(localStorage.getItem(PROFILE_STORAGE_KEY) || "null") || DEFAULT_PROFILE);
  } catch (err) {
    console.warn("Could not read local profile", err);
    return DEFAULT_PROFILE;
  }
}

function saveLocalProfile(profile) {
  localStorage.setItem(PROFILE_STORAGE_KEY, JSON.stringify(normalizeProfile(profile)));
}

function setStatus(message, isError = false) {
  const status = document.getElementById("status");
  if (!status) return;
  status.textContent = message;
  status.className = isError ? "red-text text-darken-2" : "muted";
}

function updateDifficultyValue() {
  const input = document.getElementById("difficulty");
  const value = document.getElementById("difficulty-value");
  if (input && value) value.textContent = input.value;
}

function renderSubjects(domains, profile) {
  const root = document.getElementById("subjects");
  if (!root) return;

  const excludedKinds = new Set(profile.excluded_kinds || []);
  const excludedDomains = new Set(profile.excluded_domains || []);

  root.innerHTML = SUBJECTS.map((kind) => {
    const subjectDomains = domains.filter((domain) => domain.kind === kind && domain.is_active !== false);
    const domainChecks = subjectDomains.length
      ? subjectDomains.map((domain) => `
          <label>
            <input
              type="checkbox"
              class="filled-in domain-exclude"
              value="${domain.slug}"
              data-kind="${kind}"
              ${excludedDomains.has(domain.slug) ? "checked" : ""}
            />
            <span>${titleCase(domain.label || domain.slug)}</span>
          </label>
        `).join("")
      : `<p class="muted">No active domains.</p>`;

    return `
      <div class="subject-group subject-${kind}">
        <div class="subject-title">
          <span class="subject-icon" aria-hidden="true"></span>
          <label>
            <input
              type="checkbox"
              class="filled-in kind-exclude"
              value="${kind}"
              ${excludedKinds.has(kind) ? "checked" : ""}
            />
            <span>Exclude ${titleCase(kind)}</span>
          </label>
        </div>
        <div class="domain-grid">
          ${domainChecks}
        </div>
      </div>
    `;
  }).join("");
}

function readProfileFromForm() {
  const difficulty = Number(document.getElementById("difficulty")?.value || 10);
  const excludedKinds = Array.from(document.querySelectorAll(".kind-exclude:checked"))
    .map((input) => input.value);
  const excludedDomains = Array.from(document.querySelectorAll(".domain-exclude:checked"))
    .map((input) => input.value);

  return {
    difficulty_level: difficulty,
    excluded_kinds: excludedKinds,
    excluded_domains: excludedDomains,
    reading_mode: document.querySelector("input[name='reading_mode']:checked")?.value || "steps",
    language: document.querySelector("input[name='language']:checked")?.value || "he",
  };
}

async function loadProfilePage() {
  setStatus("Loading...");
  const profile = loadLocalProfile();
  const domains = await api("/api/domains");

  const difficulty = document.getElementById("difficulty");
  if (difficulty) difficulty.value = profile.difficulty_level || 10;
  const mode = document.querySelector(`input[name='reading_mode'][value='${profile.reading_mode || "steps"}']`);
  if (mode) mode.checked = true;
  const language = document.querySelector(`input[name='language'][value='${profile.language || "he"}']`);
  if (language) language.checked = true;
  updateDifficultyValue();
  renderSubjects(domains, profile);
  setStatus("");
}

document.addEventListener("DOMContentLoaded", () => {
  const difficulty = document.getElementById("difficulty");
  if (difficulty) difficulty.addEventListener("input", updateDifficultyValue);

  const save = document.getElementById("save-profile");
  if (save) {
    save.addEventListener("click", async () => {
      try {
        setStatus("Saving...");
        saveLocalProfile(readProfileFromForm());
        setStatus("Saved on this device. Generate Today again to use the new profile.");
      } catch (err) {
        console.error(err);
        setStatus(JSON.stringify(err), true);
      }
    });
  }

  loadProfilePage().catch((err) => {
    console.error(err);
    setStatus(JSON.stringify(err), true);
  });
});
