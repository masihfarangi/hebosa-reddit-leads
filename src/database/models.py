"""
Database models for Hebosa Reddit Lead Discovery System
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    create_engine, Column, String, Integer, Float, DateTime,
    Text, Boolean, UniqueConstraint, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import os

Base = declarative_base()


class ProcessedPost(Base):
    """Track already-processed Reddit post IDs to avoid duplicates."""
    __tablename__ = "processed_posts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    reddit_post_id = Column(String(20), unique=True, nullable=False)
    subreddit = Column(String(100), nullable=False)
    processed_at = Column(DateTime, default=datetime.utcnow)
    was_lead = Column(Boolean, default=False)

    __table_args__ = (
        Index("idx_processed_post_id", "reddit_post_id"),
    )


class Lead(Base):
    """Qualified lead discovered from Reddit."""
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Reddit metadata
    reddit_post_id = Column(String(20), unique=True, nullable=False)
    reddit_username = Column(String(100), nullable=True)
    subreddit = Column(String(100), nullable=False)
    post_title = Column(String(500), nullable=False)
    post_body = Column(Text, nullable=True)
    post_url = Column(String(500), nullable=False)
    post_date = Column(DateTime, nullable=False)

    # Geographic info
    country_mentioned = Column(String(100), nullable=True)
    city_mentioned = Column(String(100), nullable=True)

    # AI Analysis
    problem_summary = Column(Text, nullable=True)
    lead_category = Column(String(100), nullable=False)
    suggested_service = Column(String(200), nullable=True)
    ai_reasoning = Column(Text, nullable=True)

    # Scoring
    intent_score = Column(Integer, default=0)      # 0-30
    pain_score = Column(Integer, default=0)        # 0-25
    urgency_score = Column(Integer, default=0)     # 0-20
    hebosa_fit_score = Column(Integer, default=0)  # 0-25
    total_score = Column(Integer, default=0)       # 0-100
    priority_level = Column(String(20), nullable=False)  # Critical/High/Medium/Low

    # System fields
    discovered_at = Column(DateTime, default=datetime.utcnow)
    is_exported = Column(Boolean, default=False)

    __table_args__ = (
        Index("idx_lead_score", "total_score"),
        Index("idx_lead_category", "lead_category"),
        Index("idx_lead_priority", "priority_level"),
        Index("idx_lead_date", "post_date"),
        Index("idx_lead_country", "country_mentioned"),
    )


class MonitoringRun(Base):
    """Track each monitoring run for audit/debug purposes."""
    __tablename__ = "monitoring_runs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    posts_fetched = Column(Integer, default=0)
    posts_analyzed = Column(Integer, default=0)
    leads_found = Column(Integer, default=0)
    subreddits_checked = Column(Text, nullable=True)
    status = Column(String(20), default="running")  # running/completed/failed
    error_message = Column(Text, nullable=True)


def get_engine(database_url: Optional[str] = None):
    url = database_url or os.getenv("DATABASE_URL", "sqlite:///./hebosa_leads.db")
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url)


def get_session_factory(engine) -> sessionmaker:
    return sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db(database_url: Optional[str] = None):
    engine = get_engine(database_url)
    Base.metadata.create_all(bind=engine)
    return engine
