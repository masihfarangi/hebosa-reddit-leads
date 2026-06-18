"""
Main monitoring engine for Hebosa Lead Discovery System.
Orchestrates data collection, AI analysis, and lead storage.
"""
from __future__ import annotations

import time
import random
from typing import Optional
from loguru import logger

from src.database.models import init_db, get_session_factory
from src.database.repository import LeadRepository
from src.collectors.reddit_collector import RedditCollector
from src.analyzers.ai_analyzer import AIAnalyzer
from src.utils.config import config


class MonitoringEngine:
    """
    Main engine that runs the lead discovery pipeline:
    1. Load processed post IDs from DB
    2. Collect new posts from Reddit
    3. Analyze each post with AI
    4. Store qualified leads
    5. Record the monitoring run
    """

    def __init__(self, database_url: Optional[str] = None):
        self.engine = init_db(database_url or config.database_url)
        self.SessionFactory = get_session_factory(self.engine)
        self.ai_analyzer = AIAnalyzer()
        logger.info("MonitoringEngine initialized")

    def run_once(self) -> dict:
        """Execute a single monitoring run and return summary stats."""
        session = self.SessionFactory()
        repo = LeadRepository(session)

        # Load already-processed IDs to avoid re-analysis
        processed_ids = repo.get_processed_ids()
        logger.info(f"Loaded {len(processed_ids)} previously-processed post IDs")

        # Create a monitoring run record
        run = repo.create_run(config.monitoring.subreddits)
        session.commit()

        collector = RedditCollector(processed_ids=processed_ids)

        posts_fetched = 0
        posts_analyzed = 0
        leads_found = 0

        try:
            for subreddit, posts in collector.collect_all():
                posts_fetched += len(posts)
                logger.info(f"Analyzing {len(posts)} posts from r/{subreddit}")

                for post in posts:
                    try:
                        # Analyze with AI
                        analysis = self.ai_analyzer.analyze(post)
                        posts_analyzed += 1

                        was_lead = False
                        if analysis and analysis.is_lead:
                            repo.save_lead(post, analysis)
                            leads_found += 1
                            was_lead = True

                        # Always mark as processed
                        repo.mark_processed(post.post_id, post.subreddit, was_lead)
                        session.commit()

                        # Small delay to respect API rate limits
                        time.sleep(0.5)

                    except Exception as e:
                        logger.error(f"Error processing post {post.post_id}: {e}")
                        session.rollback()
                        continue

            # Mark run as complete
            repo.complete_run(run, posts_fetched, posts_analyzed, leads_found)
            session.commit()

            summary = {
                "status": "completed",
                "posts_fetched": posts_fetched,
                "posts_analyzed": posts_analyzed,
                "leads_found": leads_found,
                "total_leads_in_db": repo.count_leads(),
            }

            logger.info(
                f"✅ Run complete | fetched={posts_fetched} | "
                f"analyzed={posts_analyzed} | leads={leads_found}"
            )
            return summary

        except Exception as e:
            logger.error(f"Monitoring run failed: {e}")
            repo.complete_run(run, posts_fetched, posts_analyzed, leads_found, "failed", str(e))
            session.commit()
            raise

        finally:
            session.close()

    def run_scheduler(self):
        """
        Run the engine on a schedule of every 48-72 hours (randomized).
        Blocks indefinitely — run in a background thread or container.
        """
        import schedule

        def job():
            logger.info("🚀 Scheduled monitoring run starting...")
            try:
                self.run_once()
            except Exception as e:
                logger.error(f"Scheduled run failed: {e}")

            # Schedule next run at random interval within 48-72 hours
            hours = random.randint(
                config.monitoring.interval_min_hours,
                config.monitoring.interval_max_hours
            )
            logger.info(f"⏰ Next run scheduled in {hours} hours")
            schedule.every(hours).hours.do(job)

        # Run immediately then schedule
        job()

        while True:
            schedule.run_pending()
            time.sleep(60)
