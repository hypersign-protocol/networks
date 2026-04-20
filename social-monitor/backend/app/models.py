from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Float, Boolean,
    ForeignKey, JSON, Enum as SAEnum
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import enum

from .database import Base


class Platform(str, enum.Enum):
    youtube = "youtube"
    telegram = "telegram"
    twitter = "twitter"
    instagram = "instagram"
    tiktok = "tiktok"


class Source(Base):
    """A monitored account / channel / page."""
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(SAEnum(Platform), nullable=False, index=True)
    handle = Column(String(255), nullable=False)          # @username / channel_id
    display_name = Column(String(255))
    external_id = Column(String(255))                     # platform-native ID
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    posts = relationship("Post", back_populates="source", cascade="all, delete-orphan")


class Post(Base):
    """A single piece of content scraped from a source."""
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False, index=True)
    external_id = Column(String(255), unique=True, index=True)
    platform = Column(SAEnum(Platform), nullable=False, index=True)
    url = Column(Text)
    title = Column(Text)
    body = Column(Text)
    media_type = Column(String(50))                       # video / photo / text / story
    published_at = Column(DateTime, index=True)
    scraped_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # Engagement snapshot at scrape time
    likes = Column(Integer, default=0)
    comments = Column(Integer, default=0)
    shares = Column(Integer, default=0)
    views = Column(Integer, default=0)
    reactions_raw = Column(JSON)                          # platform-specific extras

    # LLM analysis (filled after scraping)
    topics = Column(JSON)                                 # list[str]
    sentiment = Column(String(20))                        # positive / neutral / negative
    sentiment_score = Column(Float)                       # -1.0 … +1.0
    summary = Column(Text)
    analyzed_at = Column(DateTime)

    source = relationship("Source", back_populates="posts")
    comments_data = relationship("Comment", back_populates="post", cascade="all, delete-orphan")


class Comment(Base):
    """Top-level comments on a post, used for reaction analysis."""
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False, index=True)
    external_id = Column(String(255))
    author = Column(String(255))
    body = Column(Text)
    likes = Column(Integer, default=0)
    published_at = Column(DateTime)

    post = relationship("Post", back_populates="comments_data")


class AnalysisReport(Base):
    """Periodic aggregated LLM report over a time window."""
    __tablename__ = "analysis_reports"

    id = Column(Integer, primary_key=True, index=True)
    generated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    window_start = Column(DateTime)
    window_end = Column(DateTime)
    platforms = Column(JSON)                              # list of platforms included
    top_topics = Column(JSON)                             # [{"topic": str, "count": int}]
    sentiment_breakdown = Column(JSON)                    # {positive: n, neutral: n, negative: n}
    narrative = Column(Text)                              # free-form LLM summary
    model_used = Column(String(100))
