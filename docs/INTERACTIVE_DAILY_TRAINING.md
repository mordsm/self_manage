# Interactive Daily Training — audit and architecture

## Existing-system findings

### Daily plan generation

- `app_old/services/plan_generator.py` selects the daily cognitive, physical and mental exercises from the active database library. Selection is deterministic per date and rotates recently used domains/exercises.
- `app_old/services/planner_service.py` applies browser profile constraints (difficulty, excluded kinds/domains and required measurement terms).
- `training_runtime/api/routes/today.py` exposes the existing plan through `GET /api/today` and generates it through `POST /api/today/generate`.
- `training_runtime/services/on_demand_exercises.py` exports the plan to `data/daily_exercises.json`. The morning task calls this flow through `scripts/prepare_daily_exercises.ps1`.

### Exercise data

The canonical database models already cover most Mini App needs:

- `Exercise`: kind, domain, slug, label, duration, notes, ordered instructions, measurement, mistakes, score, difficulty and prerequisite/i18n metadata.
- `ExerciseMedia`: image/video/audio URL.
- `Plan` and `PlanItem`: date, order and planned duration.
- `ActionLog`: completion, time, score, before/after measures and safety feedback.

The daily JSON is a stable compatibility envelope containing `id`, `plan_item_id`, `category`, title, spoken/display text, visual asset, duration and status. The Mini App adapter extends it at read time with `interaction_kind`, `media`, `timeline` and safety text. It does not hard-code exercise IDs or a fixed daily list.

### Existing guided UI reusable parts

- `training_runtime/web/static/js/session.js` already provides Hebrew browser TTS, timers, step navigation, breathing animation, media rendering and result logging.
- `training_runtime/web/static/session.html` already provides a guided single-exercise UI.
- These were not rewritten. The Mini App is an isolated mobile flow that reuses the same concepts and static/media mount.

### Telegram integration

No application-owned Telegram Bot API integration was found inside `self_manage`. The current daily Telegram delivery is external to this project (Hermes/scheduled delivery), so it cannot itself emit a Telegram `web_app` keyboard button from this codebase. A bot token and a public HTTPS Mini App URL are required to install the button.

## Minimal-change architecture

1. **Existing Training Generator** remains unchanged and continues producing `data/daily_exercises.json`.
2. **Mini App adapter/API** in `training_runtime/api/routes/miniapp.py` reads the active database plan—the existing source of truth—and converts it into a flexible workout contract. If the database plan is temporarily unavailable, it falls back to the morning export in `data/daily_exercises.json`.
3. **Telegram Mini App UI** in `training_runtime/web/static/miniapp/` runs timers, TTS, media and deterministic synchronization locally.
4. **Authentication** validates Telegram `initData` server-side using HMAC and rejects stale/forged payloads.
5. **Per-user progress** is stored separately in `training_runtime/data/miniapp_progress.db`, keyed by verified Telegram user ID. No user can select another user's ID in production.
6. **AI is optional**. The prototype requires no language-model call. Speech synthesis and timers are browser-local; speech recognition uses the WebView/browser capability when available.

## Synchronization model

Every exercise is converted to a deterministic timeline:

```json
{
  "timeline": [
    {
      "id": "step_1",
      "at_seconds": 0,
      "instruction": "...",
      "media_index": 0
    }
  ]
}
```

The UI changes spoken instruction and media from these events. It does not infer visual changes from live speech.

## New/changed files

- Added `training_runtime/api/routes/miniapp.py` — auth, daily adapter and isolated progress API.
- Added `training_runtime/web/static/miniapp/index.html` — Hebrew RTL Mini App shell.
- Added `training_runtime/web/static/miniapp/miniapp.css` — mobile UI and breathing animation.
- Added `training_runtime/web/static/miniapp/miniapp.js` — generic training engine, voice, timers, controls and event synchronization.
- Added `scripts/configure_telegram_miniapp.py` — installs a Telegram menu button after HTTPS deployment.
- Added `tests/test_miniapp.py` — authentication, flexible adapter and user-isolation tests.
- Changed `exercise_studio/main.py` only to register the new router.
- Changed the existing Today page only to add a local “התחל אימון יומי” link.

## External services and costs

- Telegram Mini Apps and Telegram Bot API: no usage fee.
- Browser `speechSynthesis`: normally no direct API cost; Hebrew voice quality depends on Android/WebView voice availability.
- Browser `SpeechRecognition`: implementation-dependent and may be unavailable in Telegram WebView. The UI degrades safely to touch controls.
- OpenAI Realtime/WebRTC is deliberately not included in phase A/B. Add it only after real-device microphone testing and with per-user quotas.
- Public HTTPS hosting/tunnel is required. A temporary Cloudflare Tunnel can be used for validation; persistent deployment needs a stable domain/tunnel.

## Known risks / pre-mortem

1. **Android Telegram microphone support differs by version.** Verify on the target phone before selecting STT architecture. The prototype reports unsupported recognition and continues without AI.
2. **Browser TTS voices vary.** Test Hebrew pronunciation on the target Android device; server TTS can later replace it without changing the workout contract.
3. **Current daily JSON may lack `visual_asset`.** The UI shows category fallback visuals; database media should be exported consistently in the morning preparation flow.
4. **Multiple database environments were previously observed (`uv`, system Python and venv).** Do not migrate or write exercise media by numeric ID until a single runtime/database URL is verified. The Mini App reads the already-produced daily envelope, avoiding that mismatch.
5. **Telegram button cannot be installed without credentials and a stable HTTPS URL.** Keep the bot token server-side only.

## Run locally

```powershell
cd C:\workspace\self_manage
$env:SELF_MANAGE_MINIAPP_DEV_MODE="true"
uv run uvicorn exercise_studio.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/static/miniapp/index.html` and choose local preview.

## Telegram deployment

Set server-only environment values:

```text
TELEGRAM_BOT_TOKEN=<bot token>
SELF_MANAGE_MINIAPP_DEV_MODE=false
```

Expose the same FastAPI server over a stable HTTPS URL, then configure the bot:

```powershell
uv run python scripts\configure_telegram_miniapp.py --url https://YOUR-DOMAIN/static/miniapp/index.html
```

The script installs the bot menu button “התחל אימון יומי”. A second Telegram user can then open the bot and train; Telegram authentication keeps progress separate.

## Real-device acceptance test

1. Open the bot on the target Android phone.
2. Tap “התחל אימון יומי”.
3. Confirm the Mini App shows Telegram's user-specific session.
4. Start a guided exercise and verify Hebrew audio.
5. Verify image/video changes exactly on timeline steps.
6. Pause, resume, skip and go back.
7. Grant microphone permission and test a voice answer. Record whether Telegram WebView exposes `SpeechRecognition`.
8. Open from a second Telegram account and verify each account sees only its own progress.
9. Disable network/AI and verify the structured workout still runs.
