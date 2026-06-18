"""
Centralized configuration for Hebosa Lead Discovery System
"""
import os
from dataclasses import dataclass, field
from typing import List
from dotenv import load_dotenv

load_dotenv()


@dataclass
class RedditConfig:
    client_id: str = field(default_factory=lambda: os.getenv("REDDIT_CLIENT_ID", ""))
    client_secret: str = field(default_factory=lambda: os.getenv("REDDIT_CLIENT_SECRET", ""))
    user_agent: str = field(default_factory=lambda: os.getenv("REDDIT_USER_AGENT", "HebosaLeadDiscovery/1.0"))
    username: str = field(default_factory=lambda: os.getenv("REDDIT_USERNAME", ""))
    password: str = field(default_factory=lambda: os.getenv("REDDIT_PASSWORD", ""))


@dataclass
class OpenAIConfig:
    api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))


@dataclass
class MonitoringConfig:
    interval_min_hours: int = field(default_factory=lambda: int(os.getenv("MONITORING_INTERVAL_MIN", "48")))
    interval_max_hours: int = field(default_factory=lambda: int(os.getenv("MONITORING_INTERVAL_MAX", "72")))
    lookback_days: int = field(default_factory=lambda: int(os.getenv("POSTS_LOOKBACK_DAYS", "3")))
    max_posts_per_subreddit: int = field(default_factory=lambda: int(os.getenv("MAX_POSTS_PER_SUBREDDIT", "100")))
    min_lead_score: int = field(default_factory=lambda: int(os.getenv("MIN_LEAD_SCORE", "60")))
    subreddits: List[str] = field(default_factory=lambda: [
        s.strip() for s in os.getenv(
            "SUBREDDITS",
            "germany,berlin,munich,studying_in_germany,studyinGermany,translator"
        ).split(",")
    ])


@dataclass
class AppConfig:
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./hebosa_leads.db"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO"))
    log_file: str = field(default_factory=lambda: os.getenv("LOG_FILE", "logs/hebosa.log"))
    export_dir: str = field(default_factory=lambda: os.getenv("EXPORT_DIR", "exports/"))
    company_name: str = field(default_factory=lambda: os.getenv("COMPANY_NAME", "Hebosa"))
    company_tagline: str = field(default_factory=lambda: os.getenv("COMPANY_TAGLINE", "Connecting Travelers with Local Experts"))

    reddit: RedditConfig = field(default_factory=RedditConfig)
    openai: OpenAIConfig = field(default_factory=OpenAIConfig)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)


# Singleton config
config = AppConfig()


# Lead categories
LEAD_CATEGORIES = [
    "Medical Assistance",
    "Translation",
    "Business Support",
    "Student Support",
    "Housing Assistance",
    "Immigration & Bureaucracy",
    "Local Guidance",
    "Other",
]

# Priority levels and score thresholds
PRIORITY_LEVELS = {
    "Critical": (90, 100),
    "High": (75, 89),
    "Medium": (60, 74),
    "Low": (40, 59),
    "Ignore": (0, 39),
}


def get_priority(score: int) -> str:
    for level, (low, high) in PRIORITY_LEVELS.items():
        if low <= score <= high:
            return level
    return "Ignore"
