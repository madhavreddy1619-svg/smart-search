"""Guards that keep a public demo from spending unbounded LLM credits.

Counters live in the database so they hold across serverless instances
(for example on Vercel, where each request may reach a different instance).
"""
import hashlib
import logging
import os
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, insert, update
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models.usage_model import UsageCounter

logger = logging.getLogger(__name__)


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def _increment(bucket: str, expires_at: datetime) -> int:
    """Atomically add one to a counter and return its new value."""
    with SessionLocal() as db:
        for _ in range(2):
            new_count = db.execute(
                update(UsageCounter)
                .where(UsageCounter.bucket == bucket)
                .values(count=UsageCounter.count + 1)
                .returning(UsageCounter.count)
            ).scalar()
            if new_count is not None:
                db.commit()
                return new_count
            try:
                db.execute(insert(UsageCounter).values(
                    bucket=bucket, count=1, expires_at=expires_at))
                db.commit()
                return 1
            except IntegrityError:
                db.rollback()  # Another request created it first; update instead.
        raise RuntimeError("Could not update usage counter.")


def _cleanup_expired():
    with SessionLocal() as db:
        db.execute(delete(UsageCounter).where(
            UsageCounter.expires_at < datetime.now(timezone.utc)))
        db.commit()


class RateLimiter:
    """Fixed one-minute window of searches per visitor. Fails open."""

    def allow(self, client: str) -> bool:
        limit = _int_env("RATE_LIMIT_PER_MINUTE", 20)
        if limit <= 0:
            return True
        now = datetime.now(timezone.utc)
        minute = now.replace(second=0, microsecond=0)
        # Hash the address so raw visitor IPs are never stored.
        visitor = hashlib.sha256(client.encode()).hexdigest()[:32]
        try:
            if random.random() < 0.01:
                _cleanup_expired()
            count = _increment(f"rate:{visitor}:{minute:%Y%m%d%H%M}",
                               minute + timedelta(minutes=2))
        except Exception as error:
            logger.warning("Rate limit check skipped: %s", type(error).__name__)
            return True
        return count <= limit


class DailyLLMBudget:
    """Caps LLM provider calls per UTC day. -1 = no cap, 0 = rules only. Fails closed."""

    def try_consume(self) -> bool:
        limit = _int_env("DAILY_LLM_CALL_LIMIT", 300)
        if limit < 0:
            return True
        if limit == 0:
            return False
        now = datetime.now(timezone.utc)
        try:
            count = _increment(f"llm:{now:%Y%m%d}", now + timedelta(days=2))
        except Exception as error:
            logger.warning("LLM budget unavailable: %s", type(error).__name__)
            return False
        return count <= limit


search_rate_limiter = RateLimiter()
llm_budget = DailyLLMBudget()
