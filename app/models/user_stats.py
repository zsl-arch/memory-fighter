from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime

from ..database import Base


class UserStats(Base):
    __tablename__ = "user_stats"

    id = Column(Integer, primary_key=True, default=1)
    total_xp = Column(Integer, default=0)
    streak_days = Column(Integer, default=0)
    last_review_date = Column(String, nullable=True)  # YYYY-MM-DD
    total_reviews = Column(Integer, default=0)
    total_cards_created = Column(Integer, default=0)
    achievements = Column(String, default="")  # comma-separated achievement IDs
    created_at = Column(DateTime, default=datetime.utcnow)
