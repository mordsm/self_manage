from __future__ import annotations

import argparse
from contextlib import contextmanager
import json
import os
import re
import tempfile
import threading
import time
import webbrowser
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DAILY_FILE = PROJECT_ROOT / "data" / "daily_exercises.json"
DEFAULT_HOTKEY = "ctrl+alt+e"
HOTKEY_LOG_FILE = PROJECT_ROOT / "logs" / "hotkey_listener.log"
QUEUE_LOCK_FILE = PROJECT_ROOT / "data" / "daily_exercises.lock"
TRIGGER_LOCK = threading.Lock()


def write_hotkey_log(message: str) -> None:
    HOTKEY_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with HOTKEY_LOG_FILE.open("a", encoding="utf-8") as fh:
        fh.write(f"[{timestamp}] {message}\n")


@dataclass(frozen=True)
class OnDemandExercise:
    id: int
    category: str
    title: str
    speech_text: str
    visual_asset: str
    display_text: str | None = None
    status: str = "pending"
    plan_item_id: int | None = None
    minutes: int = 0

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "id": self.id,
            "category": self.category,
            "title": self.title,
            "speech_text": self.speech_text,
            "display_text": self.display_text or self.speech_text,
            "visual_asset": self.visual_asset,
            "status": self.status,
            "minutes": self.minutes,
        }
        if self.plan_item_id is not None:
            payload["plan_item_id"] = self.plan_item_id
        return payload


def daily_file_path(path: str | Path | None = None) -> Path:
    configured = path or os.environ.get("SELF_MANAGE_DAILY_EXERCISES_FILE")
    return Path(configured).expanduser() if configured else DEFAULT_DAILY_FILE


def load_daily_file(path: str | Path | None = None) -> dict[str, Any]:
    target = daily_file_path(path)
    if not target.exists():
        return {"date": str(date.today()), "exercises": []}
    with target.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    payload.setdefault("date", str(date.today()))
    payload.setdefault("exercises", [])
    return payload


def save_daily_file(payload: dict[str, Any], path: str | Path | None = None) -> Path:
    target = daily_file_path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w",
        encoding="utf-8",
        dir=str(target.parent),
        delete=False,
        suffix=".tmp",
    ) as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
        temp_name = fh.name
    Path(temp_name).replace(target)
    return target


@contextmanager
def queue_file_lock():
    QUEUE_LOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with QUEUE_LOCK_FILE.open("a+b") as fh:
        if os.name == "nt":
            import msvcrt

            while True:
                try:
                    fh.seek(0)
                    msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    time.sleep(0.05)
            try:
                yield
            finally:
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def _speech_text(item: dict[str, Any]) -> str:
    exercise = item.get("exercise") or {}
    parts = [
        exercise.get("notes") or "",
        *[str(step) for step in (exercise.get("how_to") or []) if str(step).strip()],
    ]
    return " ".join(part.strip() for part in parts if str(part).strip())


def _split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    sentences = re.split(r"(?<=[.!?。؟])\s+", text)
    return [sentence.strip() for sentence in sentences if sentence.strip()]


def _display_text(item: dict[str, Any]) -> str:
    exercise = item.get("exercise") or {}
    lines: list[str] = []
    notes = str(exercise.get("notes") or "").strip()
    if notes and notes != str(exercise.get("label") or "").strip():
        lines.extend(_split_sentences(notes))
    lines.extend(str(step).strip() for step in (exercise.get("how_to") or []) if str(step).strip())
    return "\n".join(lines)


def _visual_asset(item: dict[str, Any]) -> str:
    media = (item.get("exercise") or {}).get("media") or []
    urls: list[str] = []
    for media_item in media:
        url = (media_item.get("url") or "").strip()
        if url:
            urls.append(url)

    image_suffixes = (".png", ".gif", ".jpg", ".jpeg", ".webp")
    for url in urls:
        url_path = urlparse(url).path.lower()
        if "/on_demand_landscape_" in url_path and url_path.endswith(image_suffixes):
            return url
    for url in urls:
        url_path = urlparse(url).path.lower()
        if "/on_demand_" in url_path and url_path.endswith(image_suffixes):
            return url
    for url in urls:
        url_path = urlparse(url).path.lower()
        if url.startswith(("/static/", "assets/", "img/")) and url_path.endswith(image_suffixes):
            return url
    for url in urls:
        if urlparse(url).path.lower().endswith(image_suffixes):
            return url
    if urls:
        return urls[0]
    return ""


def _exercise_from_plan_item(item: dict[str, Any]) -> OnDemandExercise:
    exercise = item.get("exercise") or {}
    return OnDemandExercise(
        id=int(exercise.get("id") or item.get("plan_item_id") or 0),
        plan_item_id=int(item["plan_item_id"]) if item.get("plan_item_id") is not None else None,
        category=str(item.get("kind") or exercise.get("kind") or "general"),
        title=str(exercise.get("label") or exercise.get("slug") or "Exercise"),
        speech_text=_speech_text(item),
        display_text=_display_text(item),
        visual_asset=_visual_asset(item),
        status="completed" if str(item.get("status")).lower() == "completed" else "pending",
        minutes=int(exercise.get("minutes_default") or 0),
    )


def prepare_daily_exercises(
    *,
    output_path: str | Path | None = None,
    plan_date: date | None = None,
    overwrite_plan: bool = True,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate today's DB plan and export it to the local pull-based JSON queue."""

    from training_runtime.api.routes.today import GenerateTodayReq, generate_today

    if plan_date and plan_date != date.today():
        raise ValueError("prepare_daily_exercises currently exports the runtime Today plan only.")

    plan = generate_today(GenerateTodayReq(overwrite=overwrite_plan, profile=profile))
    plan_payload = plan.model_dump() if hasattr(plan, "model_dump") else dict(plan)
    exercises = [_exercise_from_plan_item(item).to_dict() for item in plan_payload.get("items", [])]
    payload = {
        "date": str(plan_date or date.today()),
        "source": "self_manage_today_plan",
        "exercises": exercises,
    }
    save_daily_file(payload, output_path)
    return payload


def claim_next_pending_exercise(path: str | Path | None = None) -> dict[str, Any] | None:
    with queue_file_lock():
        payload = load_daily_file(path)
        if payload.get("date") != str(date.today()):
            return None

        exercises = payload.get("exercises", [])
        if exercises and not any(str(exercise.get("status", "pending")).lower() == "pending" for exercise in exercises):
            for exercise in exercises:
                exercise["status"] = "pending"
                exercise.pop("completed_at", None)
            write_hotkey_log("Daily exercise queue completed; cycling back to the first exercise.")

        claimed: dict[str, Any] | None = None
        for exercise in exercises:
            if str(exercise.get("status", "pending")).lower() == "pending":
                exercise["status"] = "completed"
                exercise["completed_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
                claimed = dict(exercise)
                break

        save_daily_file(payload, path)
        return claimed


def ensure_daily_queue(path: str | Path | None = None) -> None:
    payload = load_daily_file(path)
    if payload.get("date") == str(date.today()) and payload.get("exercises"):
        return
    write_hotkey_log("Daily exercise queue is missing or empty; preparing it now.")
    try:
        prepare_daily_exercises(output_path=path)
    except Exception as exc:
        write_hotkey_log(f"Automatic prepare failed: {exc}")


def speak_text(text: str) -> None:
    if not text.strip():
        return
    try:
        import pyttsx3
    except Exception:
        return

    try:
        engine = pyttsx3.init()
        engine.say(text)
        engine.runAndWait()
    except Exception as exc:
        write_hotkey_log(f"TTS failed: {exc}")


def _resolve_asset_path(visual_asset: str) -> Path | None:
    if not visual_asset:
        return None
    if visual_asset.startswith(("http://", "https://")):
        return None
    if visual_asset.startswith("file://"):
        parsed = urlparse(visual_asset)
        path_text = unquote(parsed.path)
        if parsed.netloc:
            path_text = f"//{parsed.netloc}{path_text}"
        if "/static/" in path_text.replace("\\", "/"):
            static_tail = path_text.replace("\\", "/").split("/static/", 1)[1]
            return PROJECT_ROOT / "training_runtime" / "web" / "static" / static_tail
        return Path(path_text)
    if visual_asset.startswith("/static/"):
        return PROJECT_ROOT / "training_runtime" / "web" / "static" / visual_asset.removeprefix("/static/")

    path = Path(visual_asset)
    if path.is_absolute():
        return path

    static_path = PROJECT_ROOT / "training_runtime" / "web" / "static" / visual_asset.lstrip("/")
    if static_path.exists():
        return static_path
    return PROJECT_ROOT / visual_asset


def _resolve_asset_url(visual_asset: str) -> str:
    if not visual_asset:
        return ""
    if visual_asset.startswith(("http://", "https://")):
        return visual_asset
    path = _resolve_asset_path(visual_asset)
    if path is None:
        return ""
    return path.resolve().as_uri()


def _instruction_lines(exercise: dict[str, Any]) -> list[str]:
    display_text = str(exercise.get("display_text") or exercise.get("speech_text") or "").strip()
    return [line.strip() for line in display_text.splitlines() if line.strip()]


def show_exercise_window(exercise: dict[str, Any]) -> None:
    import tkinter as tk
    from PIL import Image, ImageTk

    root = tk.Tk()
    root.title(str(exercise.get("title") or "Self Manage Exercise"))
    width = root.winfo_screenwidth()
    height = root.winfo_screenheight()
    root.attributes("-fullscreen", True)
    root.bind("<Escape>", lambda _event: root.destroy())
    root.attributes("-topmost", True)
    root.after(1200, lambda: root.attributes("-topmost", False))

    canvas = tk.Canvas(root, background="black", highlightthickness=0, cursor="hand2")
    canvas.pack(fill="both", expand=True)
    canvas.bind("<Button-1>", lambda _event: root.destroy())

    visual_asset = str(exercise.get("visual_asset") or "")
    asset_path = _resolve_asset_path(visual_asset)
    asset_url = _resolve_asset_url(visual_asset)
    visual_is_inline = False
    if asset_path and asset_path.suffix.lower() in {".png", ".gif", ".ppm", ".pgm"} and asset_path.exists():
        try:
            with Image.open(asset_path) as opened_image:
                source_image = opened_image.copy()
            scale = min(width / source_image.width, height / source_image.height)
            image_size = (
                max(1, round(source_image.width * scale)),
                max(1, round(source_image.height * scale)),
            )
            source_image = source_image.resize(image_size, Image.Resampling.LANCZOS)
            image = ImageTk.PhotoImage(source_image)
            canvas.create_image(width // 2, height // 2, image=image, anchor="center")
            canvas.image = image

            if "/on_demand_landscape_" not in visual_asset:
                lines = [str(exercise.get("title") or "Exercise"), *_instruction_lines(exercise)[:4]]
                text = "\n".join(line for line in lines if line)
                canvas.create_rectangle(0, 0, width, max(110, height // 5), fill="#111111", outline="")
                canvas.create_text(
                    width // 2,
                    18,
                    anchor="n",
                    text=text,
                    fill="white",
                    font=("Segoe UI", 20, "bold"),
                    justify="center",
                    width=width - 80,
                )
            visual_is_inline = True
        except tk.TclError:
            visual_is_inline = False

    if asset_url and not visual_is_inline:
        root.after(250, lambda: webbrowser.open(asset_url, new=2))
        canvas.create_text(
            width // 2,
            height // 2,
            text="Opening visual guide...",
            fill="white",
            font=("Segoe UI", 20),
        )
    root.mainloop()


def trigger_next_exercise(path: str | Path | None = None) -> dict[str, Any]:
    if not TRIGGER_LOCK.acquire(blocking=False):
        write_hotkey_log("Trigger ignored because an exercise is already open.")
        return {"triggered": False, "reason": "exercise_already_open"}

    try:
        return _trigger_next_exercise(path)
    finally:
        TRIGGER_LOCK.release()


def _trigger_next_exercise(path: str | Path | None = None) -> dict[str, Any]:
    write_hotkey_log("Trigger requested.")
    ensure_daily_queue(path)
    exercise = claim_next_pending_exercise(path)
    if not exercise:
        write_hotkey_log("No pending exercises.")
        return {"triggered": False, "reason": "no_pending_exercises"}

    write_hotkey_log(f"Opening exercise: {exercise.get('title')}")
    threading.Thread(target=speak_text, args=(str(exercise.get("speech_text") or ""),), daemon=True).start()
    show_exercise_window(exercise)
    return {"triggered": True, "exercise": exercise}


def listen_for_hotkey(path: str | Path | None = None, hotkey: str | None = None) -> None:
    hotkey = hotkey or os.environ.get("SELF_MANAGE_EXERCISE_HOTKEY") or DEFAULT_HOTKEY
    write_hotkey_log(f"Listener starting with hotkey: {hotkey}")
    try:
        import keyboard
        write_hotkey_log("Using keyboard backend.")
    except Exception:
        try:
            from pynput import keyboard as pynput_keyboard
            write_hotkey_log("Using pynput backend.")
        except Exception as pynput_exc:
            write_hotkey_log("No supported hotkey backend is available.")
            raise RuntimeError(
                "Install either 'keyboard' or 'pynput' to use the global hotkey listener."
            ) from pynput_exc

        def run_trigger() -> None:
            try:
                trigger_next_exercise(path)
            except Exception as exc:
                write_hotkey_log(f"Hotkey trigger failed: {exc}")

        def on_activate() -> None:
            write_hotkey_log(f"Hotkey received: {hotkey}")
            threading.Thread(target=run_trigger, daemon=True).start()

        with pynput_keyboard.GlobalHotKeys({f"<{hotkey.replace('+', '>+<')}>": on_activate}) as listener:
            listener.join()
        return

    def run_trigger() -> None:
        try:
            trigger_next_exercise(path)
        except Exception as exc:
            write_hotkey_log(f"Hotkey trigger failed: {exc}")

    def on_hotkey() -> None:
        write_hotkey_log(f"Hotkey received: {hotkey}")
        threading.Thread(target=run_trigger, daemon=True).start()

    keyboard.add_hotkey(hotkey, on_hotkey)
    keyboard.wait()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Self Manage on-demand exercise trigger")
    parser.add_argument("--file", dest="file_path", help="Path to daily_exercises.json")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("prepare", help="Generate and export today's exercise queue")
    subparsers.add_parser("trigger", help="Run the next pending exercise once")
    listen_parser = subparsers.add_parser("listen", help="Listen for the global hotkey")
    listen_parser.add_argument("--hotkey", default=None, help=f"Default: {DEFAULT_HOTKEY}")

    args = parser.parse_args(argv)
    if args.command == "prepare":
        payload = prepare_daily_exercises(output_path=args.file_path)
        print(json.dumps({"ok": True, "count": len(payload["exercises"])}, ensure_ascii=False))
        return 0
    if args.command == "trigger":
        print(json.dumps(trigger_next_exercise(args.file_path), ensure_ascii=False))
        return 0
    if args.command == "listen":
        listen_for_hotkey(args.file_path, args.hotkey)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
