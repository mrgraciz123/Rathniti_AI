"""
Security and Authentication Utilities for Rathniti AI.
Task 3: Pre-Partnership Security Standards.

Capabilities:
- Environment-based secret loading (no hardcoded credentials).
- HMAC-SHA256 Webhook signature validation.
- In-memory sliding window rate limiting.
- Administrative authentication gating.
- Sensitive secret masking for logs and API responses.
"""

import os
import hmac
import hashlib
import time
from collections import defaultdict
from fastapi import Header, HTTPException, Request


# In-memory sliding window rate limiter: {identifier: [timestamps]}
_RATE_LIMIT_BUCKETS: dict[str, list[float]] = defaultdict(list)


def check_rate_limit(key: str, max_requests: int = 120, window_seconds: int = 60) -> bool:
    """
    Evaluates sliding-window rate limit for a client IP or vehicle ID.
    Returns True if within limit, False if rate exceeded.
    """
    now = time.time()
    cutoff = now - window_seconds
    timestamps = [t for t in _RATE_LIMIT_BUCKETS[key] if t > cutoff]
    timestamps.append(now)
    _RATE_LIMIT_BUCKETS[key] = timestamps
    return len(timestamps) <= max_requests


def verify_admin_key(x_admin_key: str | None = Header(default=None, alias="X-Admin-Key")) -> bool:
    """
    Verifies administrative authorization key for configuration endpoints.
    If ADMIN_API_KEY environment variable is configured, requires matching header.
    """
    configured_key = os.getenv("ADMIN_API_KEY")
    if configured_key:
        if not x_admin_key or not hmac.compare_digest(x_admin_key, configured_key):
            raise HTTPException(
                status_code=401,
                detail="Unauthorized: Valid X-Admin-Key header required to access administrative configuration.",
            )
    return True


def verify_webhook_signature(payload_bytes: bytes, signature_header: str | None) -> bool:
    """
    Validates HMAC-SHA256 signature for incoming Chalo partner webhooks.
    If CHALO_WEBHOOK_SECRET environment variable is set, strictly enforces signature.
    """
    secret = os.getenv("CHALO_WEBHOOK_SECRET")
    if not secret:
        # Development / Unconfigured mode: allow but warn
        return True

    if not signature_header:
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Missing X-Chalo-Signature header for partner webhook payload.",
        )

    # Format expected: sha256=<hex_digest> or raw <hex_digest>
    expected_prefix = "sha256="
    provided_hash = signature_header[len(expected_prefix):] if signature_header.startswith(expected_prefix) else signature_header

    mac = hmac.new(secret.encode("utf-8"), msg=payload_bytes, digestmod=hashlib.sha256)
    computed_hash = mac.hexdigest()

    if not hmac.compare_digest(provided_hash, computed_hash):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: Webhook signature verification failed. Invalid payload signature.",
        )
    return True


def mask_secret(value: str | None) -> str:
    """Safely masks a token or secret key for safe display/logging without exposure."""
    if not value or len(value) <= 6:
        return "[CONFIGURED_PROTECTED]"
    return f"{value[:3]}...{value[-3:]}"
