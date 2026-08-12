"""In-process sliding-window rate limiting.

Scan creation spawns a real subprocess against a real network, so it needs a
tighter budget than ordinary reads. Both budgets are configurable.

Scope: this limiter is per-process and in-memory, which is the right fit for
the single-instance deployment NetScope targets. Running multiple replicas
behind a load balancer would need a shared store (Redis); that is called out in
the roadmap rather than pretended away here.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status

from app.config import settings


class SlidingWindowLimiter:
    """Tracks request timestamps per key and rejects once the budget is spent."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        """Record a hit for ``key``.

        Returns:
            ``(allowed, retry_after_seconds)``. ``retry_after_seconds`` is 0
            when the request is allowed.
        """
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= cutoff:
                hits.popleft()

            if len(hits) >= self.max_requests:
                retry_after = max(1, int(hits[0] + self.window_seconds - now) + 1)
                return False, retry_after

            hits.append(now)

            # Opportunistic cleanup so idle clients do not accumulate forever.
            if len(self._hits) > 4096:
                self._prune(cutoff)

            return True, 0

    def _prune(self, cutoff: float) -> None:
        empty = [key for key, hits in self._hits.items() if not hits or hits[-1] <= cutoff]
        for key in empty:
            del self._hits[key]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


general_limiter = SlidingWindowLimiter(
    settings.rate_limit_requests, settings.rate_limit_window_seconds
)
scan_limiter = SlidingWindowLimiter(
    settings.scan_rate_limit_requests, settings.scan_rate_limit_window_seconds
)


def client_key(request: Request) -> str:
    """Identify the caller.

    ``request.client.host`` is used directly. NetScope does not trust
    ``X-Forwarded-For`` by default because a client can set it freely unless a
    known proxy is in front; operators behind a trusted proxy should terminate
    it there.
    """
    return request.client.host if request.client else "unknown"


def _enforce(limiter: SlidingWindowLimiter, request: Request, scope: str) -> None:
    if not settings.rate_limit_enabled:
        return

    allowed, retry_after = limiter.check(f"{scope}:{client_key(request)}")
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(f"Rate limit exceeded. Try again in {retry_after} second(s)."),
            headers={"Retry-After": str(retry_after)},
        )


def rate_limit(request: Request) -> None:
    """FastAPI dependency for general endpoints."""
    _enforce(general_limiter, request, "general")


def scan_rate_limit(request: Request) -> None:
    """FastAPI dependency for scan creation."""
    _enforce(scan_limiter, request, "scan")
