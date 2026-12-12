"""Rate limits and token budgets, the in-service layer.

Production uses several layers (see 05-production-readiness.md):
  edge / WAF        per IP and bot score, stops floods before they cost anything
  API gateway       per user and per tenant requests per minute (Envoy Gateway, Kong)
  this module       per user requests per minute, LLM token budget per user per day,
                    and a cap on requests running at once in this pod
  model gateway     tokens per minute per tenant against the provider's quota

Everything here is in memory, so each pod counts on its own. With N pods a user
could get N times the limit; that is why the shared limit lives in the gateway
(backed by Redis), and this layer is the safety net. A Redis version of the
token bucket is shown in the production-readiness guide.
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass, field


@dataclass
class LimitSettings:
    requests_per_minute: int = field(default_factory=lambda: int(os.getenv("RATE_LIMIT_PER_MINUTE", "20")))
    burst: int = field(default_factory=lambda: int(os.getenv("RATE_LIMIT_BURST", "10")))
    daily_token_budget: int = field(default_factory=lambda: int(os.getenv("DAILY_TOKEN_BUDGET", "200000")))
    max_inflight: int = field(default_factory=lambda: int(os.getenv("MAX_INFLIGHT", "50")))


class TokenBucket:
    """Classic token bucket: `rate` tokens per second refill, up to `capacity`."""

    def __init__(self, rate_per_minute: int, capacity: int):
        self.rate = rate_per_minute / 60.0
        self.capacity = max(1, capacity)
        self._state: dict[str, tuple[float, float]] = {}   # key -> (tokens, last refill time)
        self._lock = threading.Lock()

    def take(self, key: str, now: float | None = None) -> tuple[bool, float]:
        """Returns (allowed, seconds to wait before retrying)."""
        now = time.monotonic() if now is None else now
        with self._lock:
            tokens, last = self._state.get(key, (float(self.capacity), now))
            tokens = min(self.capacity, tokens + (now - last) * self.rate)
            if tokens >= 1:
                self._state[key] = (tokens - 1, now)
                return True, 0.0
            self._state[key] = (tokens, now)
            return False, (1 - tokens) / self.rate if self.rate else 60.0


class DailyBudget:
    """LLM tokens per user per UTC day. Stops one user (or one runaway loop) from spending the whole budget."""

    def __init__(self, limit: int):
        self.limit = limit
        self._used: dict[tuple[str, str], int] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _day() -> str:
        return time.strftime("%Y-%m-%d", time.gmtime())

    def remaining(self, key: str) -> int:
        with self._lock:
            return self.limit - self._used.get((key, self._day()), 0)

    def spend(self, key: str, tokens: int) -> None:
        with self._lock:
            day = self._day()
            for old in [k for k in self._used if k[1] != day]:
                del self._used[old]
            self._used[(key, day)] = self._used.get((key, day), 0) + tokens


class InflightLimiter:
    """Caps the requests running at once in this pod. When full, shed load with 503 so the
    load balancer and autoscaler react, instead of letting latency grow without bound."""

    def __init__(self, limit: int):
        self.limit = limit
        self.current = 0
        self._lock = threading.Lock()

    def try_enter(self) -> bool:
        with self._lock:
            if self.current >= self.limit:
                return False
            self.current += 1
            return True

    def leave(self) -> None:
        with self._lock:
            self.current -= 1
