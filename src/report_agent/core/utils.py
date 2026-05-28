"""Shared utility functions for the report_agent package."""
from __future__ import annotations

import re
from datetime import datetime, timezone


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


_SANITIZE_RE = re.compile(r"[^\w\s-]")


def sanitize_filename(name: str) -> str:
    """Convert a title to a safe filename."""
    safe = _SANITIZE_RE.sub("", name).strip().replace(" ", "_")
    return safe or "template"
