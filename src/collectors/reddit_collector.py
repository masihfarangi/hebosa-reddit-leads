"""
Reddit data collector using PRAW
Fetches new, hot, and rising posts from configured subreddits
"""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Iterator, List, Optional, Set
from dataclasses import dataclass

import praw
from praw.models import Submission
from tenacity import retry, stop_after_attempt, wait_exponential
from loguru import logger

from src.utils.config import config


@dataclass
class RedditPost:
    """Raw Reddit post data before analysis."""
    post_id: str
    subreddit: str
    title: str
    body: str
    url: str
    author: str
    created_utc: datetime
    score: int
    num_comments: int
    is_self: bool


class RedditCollector:
    """
    Collects Reddit posts from configured subreddits.
    Supports new, hot, and rising feed types.
    Respects rate limits and avoids duplicate processing.
    """

    def __init__(self, processed_ids: Optional[Set[str]] = None):
        self.reddit = praw.Reddit(
            client_id=config.reddit.client_id,
            client_secret=config.reddit.client_secret,
            user_agent=config.reddit.user_agent,
            username=config.reddit.username or None,
            password=config.reddit.password or None,
        )
        self.processed_ids = processed_ids or set()
        self.lookback_cutoff = datetime.now(timezone.utc) - timedelta(
            days=config.monitoring.lookback_days
        )
        logger.info(
            f"RedditCollector initialized | lookback: {config.monitoring.lookback_days} days "
            f"| cutoff: {self.lookback_cutoff.strftime('%Y-%m-%d %H:%M UTC')}"
        )

    def _submission_to_post(self, submission: Submission, subreddit_name: str) -> Optional[RedditPost]:
        """Convert a PRAW Submission to our RedditPost dataclass."""
        try:
            # Skip deleted/removed posts
            if submission.removed_by_category or not submission.author:
                return None

            # Skip if post is outside our time window
            created = datetime.fromtimestamp(submission.created_utc, tz=timezone.utc)
            if created < self.lookback_cutoff:
                return None

            # Skip already-processed posts
            if submission.id in self.processed_ids:
                return None

            body = ""
            if submission.is_self and submission.selftext:
                body = submission.selftext
                # Skip removed/deleted posts
                if body in ("[removed]", "[deleted]", ""):
                    body = ""

            return RedditPost(
                post_id=submission.id,
                subreddit=subreddit_name,
                title=submission.title,
                body=body,
                url=f"https://reddit.com{submission.permalink}",
                author=str(submission.author) if submission.author else "[deleted]",
                created_utc=created,
                score=submission.score,
                num_comments=submission.num_comments,
                is_self=submission.is_self,
            )
        except Exception as e:
            logger.warning(f"Error converting submission {getattr(submission, 'id', '?')}: {e}")
            return None

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=30))
    def _fetch_feed(self, subreddit_name: str, feed_type: str, limit: int) -> List[RedditPost]:
        """Fetch a single feed type (new/hot/rising) from a subreddit."""
        posts = []
        try:
            subreddit = self.reddit.subreddit(subreddit_name)
            feed = getattr(subreddit, feed_type)(limit=limit)

            for submission in feed:
                post = self._submission_to_post(submission, subreddit_name)
                if post:
                    posts.append(post)

            logger.debug(f"r/{subreddit_name} [{feed_type}]: fetched {len(posts)} posts")
        except Exception as e:
            logger.error(f"Failed to fetch r/{subreddit_name} [{feed_type}]: {e}")
            raise

        return posts

    def collect_subreddit(self, subreddit_name: str) -> List[RedditPost]:
        """Collect posts from all feed types for a single subreddit."""
        all_posts: dict[str, RedditPost] = {}
        limit = config.monitoring.max_posts_per_subreddit

        for feed_type in ["new", "hot", "rising"]:
            try:
                posts = self._fetch_feed(subreddit_name, feed_type, limit)
                for post in posts:
                    if post.post_id not in all_posts:
                        all_posts[post.post_id] = post
                time.sleep(1)  # Be respectful to Reddit's API
            except Exception as e:
                logger.error(f"Skipping r/{subreddit_name} [{feed_type}] after retries: {e}")

        logger.info(f"r/{subreddit_name}: {len(all_posts)} unique posts collected")
        return list(all_posts.values())

    def collect_all(self) -> Iterator[tuple[str, List[RedditPost]]]:
        """
        Collect posts from all configured subreddits.
        Yields (subreddit_name, posts) tuples.
        """
        subreddits = config.monitoring.subreddits
        logger.info(f"Starting collection from {len(subreddits)} subreddits: {subreddits}")

        for subreddit in subreddits:
            try:
                posts = self.collect_subreddit(subreddit)
                yield subreddit, posts
                time.sleep(2)  # Pause between subreddits
            except Exception as e:
                logger.error(f"Failed to collect from r/{subreddit}: {e}")
                yield subreddit, []
