"""
Tests for Hebosa Lead Discovery System
"""
import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# ── Config tests ───────────────────────────────────────────────────────────────
def test_get_priority_critical():
    from src.utils.config import get_priority
    assert get_priority(95) == "Critical"
    assert get_priority(90) == "Critical"


def test_get_priority_high():
    from src.utils.config import get_priority
    assert get_priority(80) == "High"
    assert get_priority(75) == "High"


def test_get_priority_medium():
    from src.utils.config import get_priority
    assert get_priority(65) == "Medium"


def test_get_priority_low():
    from src.utils.config import get_priority
    assert get_priority(45) == "Low"


def test_get_priority_ignore():
    from src.utils.config import get_priority
    assert get_priority(30) == "Ignore"


# ── Database tests ─────────────────────────────────────────────────────────────
def test_db_init():
    from src.database.models import init_db, get_session_factory, Lead
    engine = init_db("sqlite:///:memory:")
    SessionFactory = get_session_factory(engine)
    session = SessionFactory()
    assert session.query(Lead).count() == 0
    session.close()


def test_save_and_retrieve_lead():
    from src.database.models import init_db, get_session_factory
    from src.database.repository import LeadRepository
    from src.collectors.reddit_collector import RedditPost
    from src.analyzers.ai_analyzer import LeadAnalysis

    engine = init_db("sqlite:///:memory:")
    session = get_session_factory(engine)()
    repo = LeadRepository(session)

    post = RedditPost(
        post_id="abc123",
        subreddit="germany",
        title="Need a translator for my doctor appointment in Berlin",
        body="I have an appointment next week and don't speak German at all.",
        url="https://reddit.com/r/germany/abc123",
        author="test_user",
        created_utc=datetime.now(timezone.utc),
        score=5,
        num_comments=2,
        is_self=True,
    )

    analysis = LeadAnalysis(
        is_lead=True,
        intent_score=28,
        pain_score=22,
        urgency_score=15,
        hebosa_fit_score=25,
        total_score=90,
        lead_category="Medical Assistance",
        priority_level="Critical",
        country_mentioned="Germany",
        city_mentioned="Berlin",
        problem_summary="User needs a medical interpreter for a doctor appointment in Berlin.",
        suggested_service="Medical Interpreter",
        reasoning="Direct need for medical interpretation in Germany — perfect Hebosa use case.",
    )

    lead = repo.save_lead(post, analysis)
    session.commit()

    retrieved = repo.get_leads(min_score=80)
    assert len(retrieved) == 1
    assert retrieved[0].reddit_post_id == "abc123"
    assert retrieved[0].total_score == 90
    assert retrieved[0].lead_category == "Medical Assistance"

    session.close()


def test_processed_ids():
    from src.database.models import init_db, get_session_factory
    from src.database.repository import LeadRepository

    engine = init_db("sqlite:///:memory:")
    session = get_session_factory(engine)()
    repo = LeadRepository(session)

    repo.mark_processed("post_1", "germany", was_lead=True)
    repo.mark_processed("post_2", "berlin", was_lead=False)
    session.commit()

    ids = repo.get_processed_ids()
    assert "post_1" in ids
    assert "post_2" in ids
    assert "post_3" not in ids

    session.close()


# ── Score calculation tests ────────────────────────────────────────────────────
def test_score_clamping():
    from src.analyzers.ai_analyzer import AIAnalyzer

    analyzer = AIAnalyzer.__new__(AIAnalyzer)

    data = {
        "intent_score": 999,   # Should clamp to 30
        "pain_score": -5,      # Should clamp to 0
        "urgency_score": 20,
        "hebosa_fit_score": 25,
        "lead_category": "Medical Assistance",
    }
    result = analyzer._validate_and_clamp(data)
    assert result["intent_score"] == 30
    assert result["pain_score"] == 0


# ── Export tests ───────────────────────────────────────────────────────────────
def test_leads_to_dataframe():
    from src.database.models import init_db, get_session_factory
    from src.database.repository import LeadRepository
    from src.collectors.reddit_collector import RedditPost
    from src.analyzers.ai_analyzer import LeadAnalysis
    from src.exporters.csv_excel_exporter import leads_to_dataframe

    engine = init_db("sqlite:///:memory:")
    session = get_session_factory(engine)()
    repo = LeadRepository(session)

    post = RedditPost(
        post_id="export_test",
        subreddit="munich",
        title="Housing help needed in Munich",
        body="Looking for a flat in Munich, can anyone help?",
        url="https://reddit.com/r/munich/export_test",
        author="test_user2",
        created_utc=datetime.now(timezone.utc),
        score=3,
        num_comments=1,
        is_self=True,
    )

    analysis = LeadAnalysis(
        is_lead=True,
        intent_score=25,
        pain_score=22,
        urgency_score=10,
        hebosa_fit_score=25,
        total_score=82,
        lead_category="Housing Assistance",
        priority_level="High",
        country_mentioned="Germany",
        city_mentioned="Munich",
        problem_summary="User is looking for housing assistance in Munich.",
        suggested_service="Housing Assistance",
        reasoning="Clear housing need in Germany — Hebosa can help.",
    )

    repo.save_lead(post, analysis)
    session.commit()

    leads = repo.get_all_leads()
    df = leads_to_dataframe(leads)
    session.close()

    assert len(df) == 1
    assert df.iloc[0]["Category"] == "Housing Assistance"
    assert df.iloc[0]["Score"] == 82
