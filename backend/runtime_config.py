"""Runtime separation for development, automated tests, and production."""

import os
from typing import Literal

RuntimeEnvironment = Literal["development", "testing", "demo", "production"]
_VALID_ENVIRONMENTS = {"development", "testing", "demo", "production"}


def get_runtime_environment() -> RuntimeEnvironment:
    """Missing configuration defaults to production, never to demo data."""
    value = os.getenv("RATHNITI_ENV", "production").strip().lower()
    if value not in _VALID_ENVIRONMENTS:
        raise RuntimeError(
            "RATHNITI_ENV must be development, testing, demo, or production; "
            "refusing to start with an ambiguous runtime mode."
        )
    return value  # type: ignore[return-value]


def is_production() -> bool:
    return get_runtime_environment() == "production"


def is_demo() -> bool:
    return get_runtime_environment() == "demo"
