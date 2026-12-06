from __future__ import annotations

import json
import logging
import os
from http.client import HTTPConnection
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def submit_exercise_to_forge(source_record_id: str, payload: dict) -> None:
    base_url = os.environ.get("AGENT_FORGE_URL", "http://127.0.0.1:8877").rstrip("/")
    timeout = float(os.environ.get("AGENT_FORGE_TIMEOUT_SECONDS", "2"))
    parsed = urlparse(base_url)
    if parsed.scheme != "http":
        logger.error("Agent Forge URL must use local HTTP: %s", base_url)
        return
    body = json.dumps(
        {"source_record_id": source_record_id, "payload": payload}
    ).encode("utf-8")
    connection = HTTPConnection(parsed.hostname, parsed.port or 80, timeout=timeout)
    try:
        path = f"{parsed.path.rstrip('/')}/api/evaluate/exercise"
        connection.request(
            "POST",
            path,
            body=body,
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        response.read()
        if response.status >= 400:
            raise RuntimeError(
                f"Agent Forge returned HTTP {response.status} {response.reason}"
            )
        logger.info("Agent Forge evaluated %s", source_record_id)
    except Exception:
        logger.exception("Agent Forge submission failed for %s", source_record_id)
    finally:
        connection.close()
