from datetime import datetime

from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from ..database import Base


class ReviewLog(Base):
    __tablename__ = "review_logs"

    id = Column(Integer, primary_key=True, index=True)
    card_id = Column(Integer, ForeignKey("cards.id"), nullable=False)
    quality = Column(Integer, nullable=False)  # 0-5
    easiness_before = Column(Float)
    easiness_after = Column(Float)
    interval_before = Column(Integer)
    interval_after = Column(Integer)
    xp_earned = Column(Integer, default=0)
    reviewed_at = Column(DateTime, default=datetime.utcnow)

    card = relationship("Card", back_populates="review_logs")
