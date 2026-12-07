from sqlalchemy import Column, DateTime, Integer, String

from app.models.product_model import Base


class UsageCounter(Base):
    """A counter for one time window, e.g. one visitor's searches in one minute."""

    __tablename__ = "usage_counters"

    bucket = Column(String(96), primary_key=True)
    count = Column(Integer, nullable=False, default=0)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
