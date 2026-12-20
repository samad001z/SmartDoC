"""Shared production admission control. A paid attempt needs three unique slots."""

import hashlib
import hmac
import os
from datetime import datetime, timezone
from ipaddress import ip_address

HOURLY = 5
DAILY = 20
TOTAL = 60
PREFIX = "smartdoc/quota/"


class LimitReached(Exception):
    pass


def reserve(address):
    from vercel.blob.sync import put_blob, query_blobs

    now = datetime.now(timezone.utc)
    hour = now.strftime("%Y%m%d%H")
    # Vercel supplies the client IP. Rotate its pseudonym every UTC hour.
    identity = f"{hour}/{ip_address(address).compressed}"
    visitor = hmac.new(
        os.environ["NEBIUS_API_KEY"].encode(), identity.encode(), hashlib.sha256
    ).hexdigest()[:32]
    limits = [
        ("total", TOTAL, "The review budget has been used. Try a saved example."),
        (
            now.strftime("day/%Y%m%d"),
            DAILY,
            "Daily site limit reached. Try after midnight UTC or use an example.",
        ),
        (
            f"hour/{hour}/{visitor}",
            HOURLY,
            "Five uploads per IP per hour. Try next UTC hour or use an example.",
        ),
    ]
    existing = {entry.pathname for entry in query_blobs(prefix=PREFIX)}
    claims = []
    for key, capacity, message in limits:
        for i in range(capacity):
            slot = f"{PREFIX}{key}/{i}"
            if slot not in existing:
                claims.append(slot)
                break
        else:
            raise LimitReached(message)

    # Listing is only a hint. Never overwrite a slot if another worker won
    # the race. A partial reservation or timeout consumes slots conservatively.
    for slot in reversed(claims):
        result = put_blob(
            slot, b"1", access="private", allow_overwrite=False, add_random_suffix=False
        )
        if result.pathname != slot:
            raise RuntimeError("Quota reservation failed")
