import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request, Response

CAPTURE_DIR = Path("captures")
CAPTURE_DIR.mkdir(exist_ok=True)

app = FastAPI()
seen_event_ids: set[str] = set()


@app.post("/webhooks")
async def capture(request: Request) -> Response:
    raw_body = await request.body()
    headers = dict(request.headers)

    hmac_valid = None
    secret = os.environ.get("SHOPIFY_CLIENT_SECRET")
    if secret:
        digest = hmac.new(secret.encode(), raw_body, hashlib.sha256).digest()
        expected = base64.b64encode(digest).decode()
        hmac_valid = hmac.compare_digest(expected, headers.get("x-shopify-hmac-sha256", ""))

    event_id = headers.get("x-shopify-event-id", "")
    status = 200
    # Deliberate 500 on the first delivery of each event forces a Shopify retry,
    # so Webhook-Id and Event-Id can be compared across attempts.
    if os.environ.get("FAIL_FIRST") == "1" and event_id not in seen_event_ids:
        seen_event_ids.add(event_id)
        status = 500

    now = datetime.now(timezone.utc)
    topic = headers.get("x-shopify-topic", "unknown").replace("/", "_")
    webhook_id = headers.get("x-shopify-webhook-id", "none")
    stem = f"{now:%Y%m%dT%H%M%S%f}_{topic}_{webhook_id}"
    (CAPTURE_DIR / f"{stem}.body").write_bytes(raw_body)
    (CAPTURE_DIR / f"{stem}.meta.json").write_text(
        json.dumps(
            {"received_at": now.isoformat(), "returned": status, "hmac_valid": hmac_valid, "headers": headers},
            indent=2,
        ),
        encoding="utf-8",
    )
    return Response(status_code=status)
