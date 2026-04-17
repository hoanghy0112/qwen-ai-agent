"""Tiny helper for structured I/O step logging.

Usage:
    from app.utils.debug_log import log_step
    log_step(logger, "flow2.search", "input", {"query": query})
    log_step(logger, "flow2.search", "output", {"hits": n})
"""

from __future__ import annotations

import json
import logging
from typing import Any

MAX_STRING = 500
MAX_ARRAY = 10


def _shrink(value: Any) -> Any:
    if isinstance(value, str):
        if len(value) > MAX_STRING:
            return value[:MAX_STRING] + f"…(+{len(value) - MAX_STRING} chars)"
        return value
    if isinstance(value, list):
        # drop embeddings (long float arrays)
        if len(value) > 100 and value and isinstance(value[0], (int, float)):
            return f"[float[{len(value)}]]"
        if len(value) > MAX_ARRAY:
            return [_shrink(v) for v in value[:MAX_ARRAY]] + [
                f"…(+{len(value) - MAX_ARRAY} more)"
            ]
        return [_shrink(v) for v in value]
    if isinstance(value, dict):
        return {k: _shrink(v) for k, v in value.items()}
    return value


def _safe_stringify(value: Any) -> str:
    try:
        return json.dumps(_shrink(value), ensure_ascii=False, default=str)
    except Exception as exc:  # pragma: no cover — last-resort
        return f"<log serialization failed: {exc}>"


def log_step(
    logger: logging.Logger,
    step: str,
    direction: str,
    payload: Any,
) -> None:
    """Emit a one-line structured I/O log."""
    logger.info(
        "[%s] %s %s",
        step,
        direction.upper(),
        _safe_stringify(payload),
    )
