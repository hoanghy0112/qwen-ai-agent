"""Simple in-memory rate limiter for FAQ endpoint."""
from __future__ import annotations

import time
from collections import defaultdict
from typing import Any

from app.logging_config import get_logger

logger = get_logger("rate_limiter")


class RateLimiter:
    """Token bucket rate limiter with sliding window."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._requests: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, key: str) -> bool:
        """Check if request is allowed for the given key."""
        now = time.time()
        window_start = now - self._window_seconds

        # Remove old requests outside the window
        self._requests[key] = [
            timestamp
            for timestamp in self._requests[key]
            if timestamp > window_start
        ]

        # Check if under limit
        if len(self._requests[key]) >= self._max_requests:
            logger.warning(
                "Rate limit exceeded",
                extra={"extra": {"key": key, "max_requests": self._max_requests}},
            )
            return False

        # Record this request
        self._requests[key].append(now)
        return True

    def cleanup(self) -> None:
        """Remove expired entries to free memory."""
        now = time.time()
        window_start = now - self._window_seconds
        keys_to_remove = []

        for key in self._requests:
            self._requests[key] = [
                timestamp
                for timestamp in self._requests[key]
                if timestamp > window_start
            ]
            if not self._requests[key]:
                keys_to_remove.append(key)

        for key in keys_to_remove:
            del self._requests[key]


# Global rate limiter for FAQ: 20 requests per minute per session
faq_rate_limiter = RateLimiter(max_requests=20, window_seconds=60)
