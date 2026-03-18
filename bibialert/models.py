"""
BINALERT - Database Models
"""

from sqlalchemy import (
    create_engine, Column, String, Integer, Boolean,
    DateTime, Text, Float
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql://binalert:password@localhost/binalert"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()


class Opportunity(Base):
    __tablename__ = "opportunities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(255), nullable=False)
    platform = Column(String(100))
    category = Column(String(50))
    reward = Column(String(100))
    deadline = Column(String(100))
    difficulty = Column(String(20), default="Easy")
    link = Column(String(500), unique=True)
    project_name = Column(String(100))
    raw_text = Column(Text)
    score = Column(Integer, default=0)
    is_trending = Column(Boolean, default=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "platform": self.platform,
            "category": self.category,
            "reward": self.reward,
            "deadline": self.deadline,
            "difficulty": self.difficulty,
            "link": self.link,
            "project_name": self.project_name,
            "score": self.score,
            "is_trending": self.is_trending,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


def get_db():
    return SessionLocal()


def init_db():
    Base.metadata.create_all(bind=engine)
    print("✅ Database initialized")
