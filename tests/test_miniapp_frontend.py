from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class MiniAppFrontendTests(unittest.TestCase):
    def test_guidance_uses_authenticated_natural_voice_endpoint(self) -> None:
        source = (ROOT / "training_runtime/web/static/miniapp/miniapp.js").read_text(encoding="utf-8")
        self.assertIn('fetch("/api/miniapp/tts"', source)
        self.assertIn("response.blob()", source)

    def test_media_is_rendered_inside_each_exercise_before_instructions(self) -> None:
        source = (ROOT / "training_runtime/web/static/miniapp/index.html").read_text(encoding="utf-8")
        self.assertLess(source.index('id="media-stage"'), source.index('class="instruction-panel"'))

    def test_telegram_fullscreen_and_share_controls_are_available(self) -> None:
        html = (ROOT / "training_runtime/web/static/miniapp/index.html").read_text(encoding="utf-8")
        script = (ROOT / "training_runtime/web/static/miniapp/miniapp.js").read_text(encoding="utf-8")
        self.assertIn('id="fullscreen-app"', html)
        self.assertIn('id="share-app"', html)
        self.assertIn("requestFullscreen", script)
        self.assertIn("https://t.me/DailyTrainingMBot", script)
        self.assertIn("openTelegramLink", script)

    def test_existing_image_takes_priority_over_breathing_animation(self) -> None:
        source = (ROOT / "training_runtime/web/static/miniapp/miniapp.js").read_text(encoding="utf-8")
        show_media = source[source.index("function showMedia"):source.index("function renderExercise")]
        self.assertLess(show_media.index("if (media)"), show_media.index('ex.interaction_kind === "breathing"'))

    def test_each_timed_segment_has_its_own_countdown(self) -> None:
        source = (ROOT / "training_runtime/web/static/miniapp/miniapp.js").read_text(encoding="utf-8")
        self.assertIn("step.duration_seconds", source)
        self.assertIn('$("overall-time").textContent', source)

    def test_daily_dashboard_contains_all_requested_sources(self) -> None:
        html = (ROOT / "training_runtime/web/static/miniapp/index.html").read_text(encoding="utf-8")
        script = (ROOT / "training_runtime/web/static/miniapp/miniapp.js").read_text(encoding="utf-8")
        for source in ("trello", "mail", "calendar", "tasks"):
            self.assertIn(f'id="dashboard-{source}"', html)
        self.assertIn('api("/api/miniapp/dashboard"', script)


if __name__ == "__main__":
    unittest.main()
