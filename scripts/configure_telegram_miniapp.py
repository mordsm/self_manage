from __future__ import annotations

import argparse
import json
import os
from urllib import error, request


def telegram_call(token: str, method: str, payload: dict) -> dict:
    req = request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=20) as response:
            body = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"Telegram API failed ({exc.code}): {detail}") from exc
    if not body.get("ok"):
        raise SystemExit(f"Telegram API rejected request: {body}")
    return body


def main() -> int:
    parser = argparse.ArgumentParser(description="Install the Self Manage Telegram Mini App menu button")
    parser.add_argument("--url", required=True, help="Public HTTPS URL ending in /static/miniapp/index.html")
    parser.add_argument("--text", default="התחל אימון יומי")
    args = parser.parse_args()

    if not args.url.startswith("https://"):
        raise SystemExit("Mini App URL must use HTTPS")
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not configured")

    telegram_call(
        token,
        "setChatMenuButton",
        {
            "menu_button": {
                "type": "web_app",
                "text": args.text,
                "web_app": {"url": args.url},
            }
        },
    )
    print(f"Telegram Mini App menu button installed: {args.text} -> {args.url}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
