from __future__ import annotations

import time
from contextlib import contextmanager
from typing import Any

from app.logging_config import get_logger

logger = get_logger("observability")

try:
    from langsmith import traceable
except Exception:  # pragma: no cover

    def traceable(*_args: Any, **_kwargs: Any):
        def decorator(func):
            return func

        return decorator


@contextmanager
def timed_step(step_name: str, metadata: dict[str, Any]):
    started = time.perf_counter()
    try:
        yield
    finally:
        latency_ms = int((time.perf_counter() - started) * 1000)
        logger.info(
            f"Step completed: {step_name}",
            extra={
                "extra": {**metadata, "step_name": step_name, "latency_ms": latency_ms}
            },
        )
