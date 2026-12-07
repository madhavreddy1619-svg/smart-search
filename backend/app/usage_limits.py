"""In-memory guards that keep a public demo from spending unbounded LLM credits.

Both limits live in process memory, which suits the single-instance demo
deployment. They reset when the process restarts.
"""
import os
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


class RateLimiter:
    """Sliding one-minute window of requests per client address."""

    def __init__(self):
        self._lock = threading.Lock()
        self._hits: dict[str, deque] = defaultdict(deque)

    def allow(self, client: str) -> bool:
        limit = _int_env("RATE_LIMIT_PER_MINUTE", 20)
        if limit <= 0:
            return True
        now = time.monotonic()
        with self._lock:
            hits = self._hits[client]
            while hits and now - hits[0] >= 60:
                hits.popleft()
            if len(hits) >= limit:
                return False
            hits.append(now)
            if len(self._hits) > 10_000:
                for key in [k for k, v in self._hits.items() if not v]:
                    del self._hits[key]
            return True

    def reset(self):
        with self._lock:
            self._hits.clear()


class DailyLLMBudget:
    """Caps LLM provider calls per UTC day; -1 disables the cap, 0 disables AI."""

    def __init__(self):
        self._lock = threading.Lock()
        self._day = None
        self._used = 0

    def try_consume(self) -> bool:
        limit = _int_env("DAILY_LLM_CALL_LIMIT", 300)
        if limit < 0:
            return True
        today = datetime.now(timezone.utc).date()
        with self._lock:
            if self._day != today:
                self._day, self._used = today, 0
            if self._used >= limit:
                return False
            self._used += 1
            return True

    def reset(self):
        with self._lock:
            self._day, self._used = None, 0


search_rate_limiter = RateLimiter()
llm_budget = DailyLLMBudget()
