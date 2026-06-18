"""
AI-powered lead analyzer using OpenAI.
Performs semantic analysis to detect, score, and categorize leads.
Does NOT rely on keyword matching alone.
"""
from __future__ import annotations

import json
import re
from typing import Optional
from dataclasses import dataclass

from openai import OpenAI
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from src.utils.config import config, LEAD_CATEGORIES, get_priority
from src.collectors.reddit_collector import RedditPost


@dataclass
class LeadAnalysis:
    """Full AI analysis result for a single post."""
    is_lead: bool

    # Scores
    intent_score: int       # 0-30
    pain_score: int         # 0-25
    urgency_score: int      # 0-20
    hebosa_fit_score: int   # 0-25
    total_score: int        # 0-100

    # Classification
    lead_category: str
    priority_level: str

    # Geographic
    country_mentioned: Optional[str]
    city_mentioned: Optional[str]

    # AI-generated content
    problem_summary: str
    suggested_service: str
    reasoning: str


SYSTEM_PROMPT = """You are a lead qualification specialist for Hebosa — a platform connecting travelers, 
international students, business visitors, medical tourists, and immigrants in Germany with local helpers 
who provide:
- Translation services
- Interpretation for meetings/appointments
- Medical appointment assistance
- Local guidance
- University/student support
- Housing assistance
- Business trip & trade fair support
- Bureaucratic & administrative help

Your job is to analyze Reddit posts and determine if the author needs a service Hebosa can provide.

GOOD LEADS are people who:
- Need a translator/interpreter for German
- Need help navigating German healthcare
- Are struggling with German bureaucracy or administration
- Need local guidance in a German city
- Need housing help in Germany
- Are students needing support in Germany
- Are on a business trip and need help
- Are medical tourists needing assistance

BAD LEADS are:
- Political discussions or news
- Memes or jokes
- General complaints with no action needed
- Tourism discussions without a real personal problem
- Job ads
- Entertainment content
- People offering help (not seeking it)
- Bot posts or spam

You must respond ONLY with a valid JSON object — no preamble, no markdown fences."""

ANALYSIS_PROMPT = """Analyze this Reddit post and determine if it's a lead for Hebosa.

Post from r/{subreddit}:
Title: {title}
Body: {body}

Respond with ONLY this JSON structure:

{{
  "is_lead": true/false,
  "intent_score": <0-30>,
  "pain_score": <0-25>,
  "urgency_score": <0-20>,
  "hebosa_fit_score": <0-25>,
  "lead_category": "<one of: {categories}>",
  "country_mentioned": "<country or null>",
  "city_mentioned": "<city or null>",
  "problem_summary": "<max 3 sentences summarizing their problem>",
  "suggested_service": "<specific Hebosa service, e.g. German-Persian Translator, Medical Interpreter, etc.>",
  "reasoning": "<1-2 sentences explaining why this is or isn't a qualified lead>"
}}

Scoring guide:
- intent_score (0-30): 30=urgent help request, 20=advice seeking, 5=general discussion
- pain_score (0-25): 25=medical issue, 22=housing crisis, 20=translation barrier, 5=minor inconvenience
- urgency_score (0-20): 20=appointment tomorrow, 15=need next week, 5=no timeframe
- hebosa_fit_score (0-25): 25=directly matches Hebosa services, 10=partially related, 0=not related

If is_lead is false, set all scores to 0."""


class AIAnalyzer:
    """
    Analyzes Reddit posts using OpenAI to determine lead quality.
    Uses semantic understanding — not just keywords.
    """

    def __init__(self):
        self.client = OpenAI(api_key=config.openai.api_key)
        self.model = config.openai.model
        self.categories_str = ", ".join(LEAD_CATEGORIES)
        logger.info(f"AIAnalyzer initialized with model: {self.model}")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
    def _call_openai(self, title: str, body: str, subreddit: str) -> dict:
        """Make the OpenAI API call and return parsed JSON."""
        prompt = ANALYSIS_PROMPT.format(
            subreddit=subreddit,
            title=title,
            body=body[:2000] if body else "(no body text)",
            categories=self.categories_str,
        )

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=600,
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        return json.loads(content)

    def _validate_and_clamp(self, data: dict) -> dict:
        """Validate score ranges and clamp to allowed bounds."""
        data["intent_score"] = max(0, min(30, int(data.get("intent_score", 0))))
        data["pain_score"] = max(0, min(25, int(data.get("pain_score", 0))))
        data["urgency_score"] = max(0, min(20, int(data.get("urgency_score", 0))))
        data["hebosa_fit_score"] = max(0, min(25, int(data.get("hebosa_fit_score", 0))))

        if data.get("lead_category") not in LEAD_CATEGORIES:
            data["lead_category"] = "Other"

        return data

    def analyze(self, post: RedditPost) -> Optional[LeadAnalysis]:
        """
        Analyze a single Reddit post for lead potential.
        Returns LeadAnalysis or None if analysis fails.
        """
        # Quick pre-filter: skip posts with no meaningful content
        content_length = len(post.title) + len(post.body or "")
        if content_length < 20:
            logger.debug(f"Skipping post {post.post_id}: too short")
            return None

        # Skip obvious non-leads (bot accounts, AutoModerator, etc.)
        if post.author.lower() in ("automoderator", "[deleted]", "bot", ""):
            return None

        try:
            raw = self._call_openai(post.title, post.body, post.subreddit)
            raw = self._validate_and_clamp(raw)

            is_lead = raw.get("is_lead", False)

            total_score = (
                raw["intent_score"]
                + raw["pain_score"]
                + raw["urgency_score"]
                + raw["hebosa_fit_score"]
            )

            priority = get_priority(total_score)

            analysis = LeadAnalysis(
                is_lead=is_lead and total_score >= config.monitoring.min_lead_score,
                intent_score=raw["intent_score"],
                pain_score=raw["pain_score"],
                urgency_score=raw["urgency_score"],
                hebosa_fit_score=raw["hebosa_fit_score"],
                total_score=total_score,
                lead_category=raw.get("lead_category", "Other"),
                priority_level=priority,
                country_mentioned=raw.get("country_mentioned"),
                city_mentioned=raw.get("city_mentioned"),
                problem_summary=raw.get("problem_summary", ""),
                suggested_service=raw.get("suggested_service", ""),
                reasoning=raw.get("reasoning", ""),
            )

            if analysis.is_lead:
                logger.info(
                    f"✓ LEAD [{priority}] score={total_score} | "
                    f"r/{post.subreddit} | {post.title[:60]}..."
                )
            else:
                logger.debug(f"✗ Not a lead | r/{post.subreddit} | {post.title[:50]}")

            return analysis

        except json.JSONDecodeError as e:
            logger.error(f"JSON parse error for post {post.post_id}: {e}")
            return None
        except Exception as e:
            logger.error(f"Analysis failed for post {post.post_id}: {e}")
            return None
