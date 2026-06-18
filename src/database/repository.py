"""
Lead repository — handles all database read/write operations.
"""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Set
from sqlalchemy.orm import Session

from src.database.models import Lead, ProcessedPost, MonitoringRun
from src.collectors.reddit_collector import RedditPost
from src.analyzers.ai_analyzer import LeadAnalysis
from loguru import logger


class LeadRepository:
    """Data access layer for leads and monitoring runs."""

    def __init__(self, session: Session):
        self.session = session

    # ── Processed Posts ──────────────────────────────────────────────────

    def get_processed_ids(self) -> Set[str]:
        """Load all previously-processed post IDs."""
        rows = self.session.query(ProcessedPost.reddit_post_id).all()
        return {r[0] for r in rows}

    def mark_processed(self, post_id: str, subreddit: str, was_lead: bool = False):
        """Record that a post has been processed."""
        existing = self.session.query(ProcessedPost).filter_by(reddit_post_id=post_id).first()
        if not existing:
            record = ProcessedPost(
                reddit_post_id=post_id,
                subreddit=subreddit,
                was_lead=was_lead,
            )
            self.session.add(record)

    # ── Leads ─────────────────────────────────────────────────────────────

    def save_lead(self, post: RedditPost, analysis: LeadAnalysis) -> Lead:
        """Save a qualified lead to the database."""
        existing = self.session.query(Lead).filter_by(reddit_post_id=post.post_id).first()
        if existing:
            logger.debug(f"Lead {post.post_id} already exists, skipping")
            return existing

        lead = Lead(
            reddit_post_id=post.post_id,
            reddit_username=post.author,
            subreddit=post.subreddit,
            post_title=post.title,
            post_body=post.body[:5000] if post.body else "",
            post_url=post.url,
            post_date=post.created_utc,
            country_mentioned=analysis.country_mentioned,
            city_mentioned=analysis.city_mentioned,
            problem_summary=analysis.problem_summary,
            lead_category=analysis.lead_category,
            suggested_service=analysis.suggested_service,
            ai_reasoning=analysis.reasoning,
            intent_score=analysis.intent_score,
            pain_score=analysis.pain_score,
            urgency_score=analysis.urgency_score,
            hebosa_fit_score=analysis.hebosa_fit_score,
            total_score=analysis.total_score,
            priority_level=analysis.priority_level,
        )
        self.session.add(lead)
        self.session.flush()
        logger.debug(f"Lead saved: {lead.id} | {post.title[:50]}")
        return lead

    def get_leads(
        self,
        min_score: int = 0,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        country: Optional[str] = None,
        subreddit: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 1000,
    ) -> List[Lead]:
        """Query leads with optional filters."""
        q = self.session.query(Lead)

        if min_score:
            q = q.filter(Lead.total_score >= min_score)
        if category:
            q = q.filter(Lead.lead_category == category)
        if priority:
            q = q.filter(Lead.priority_level == priority)
        if country:
            q = q.filter(Lead.country_mentioned.ilike(f"%{country}%"))
        if subreddit:
            q = q.filter(Lead.subreddit == subreddit)
        if date_from:
            q = q.filter(Lead.post_date >= date_from)
        if date_to:
            q = q.filter(Lead.post_date <= date_to)

        return q.order_by(Lead.total_score.desc()).limit(limit).all()

    def get_all_leads(self) -> List[Lead]:
        return self.session.query(Lead).order_by(Lead.total_score.desc()).all()

    def count_leads(self) -> int:
        return self.session.query(Lead).count()

    def average_score(self) -> float:
        from sqlalchemy import func
        result = self.session.query(func.avg(Lead.total_score)).scalar()
        return round(float(result or 0), 1)

    # ── Monitoring Runs ───────────────────────────────────────────────────

    def create_run(self, subreddits: List[str]) -> MonitoringRun:
        run = MonitoringRun(subreddits_checked=",".join(subreddits))
        self.session.add(run)
        self.session.flush()
        return run

    def complete_run(
        self,
        run: MonitoringRun,
        posts_fetched: int,
        posts_analyzed: int,
        leads_found: int,
        status: str = "completed",
        error: Optional[str] = None,
    ):
        run.finished_at = datetime.utcnow()
        run.posts_fetched = posts_fetched
        run.posts_analyzed = posts_analyzed
        run.leads_found = leads_found
        run.status = status
        run.error_message = error

    def get_last_run(self) -> Optional[MonitoringRun]:
        return (
            self.session.query(MonitoringRun)
            .order_by(MonitoringRun.started_at.desc())
            .first()
        )
