"""
Background scheduler — runs as a separate process alongside the FastAPI app.
Usage:  python -m backend.scheduler
"""
import asyncio
import logging
import os
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from dotenv import load_dotenv

load_dotenv()

from app.database import SessionLocal
from app.models import AnalysisReport, Platform, Post, Source
from app.llm.analyzer import LLMAnalyzer
from app.scrapers import (
    InstagramScraper,
    TelegramScraper,
    TikTokScraper,
    TwitterScraper,
    YouTubeScraper,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

_SCRAPER_MAP = {
    Platform.youtube: YouTubeScraper,
    Platform.telegram: TelegramScraper,
    Platform.twitter: TwitterScraper,
    Platform.instagram: InstagramScraper,
    Platform.tiktok: TikTokScraper,
}

_scraper_instances: dict = {}


def _get_scraper(platform: Platform):
    if platform not in _scraper_instances:
        cls = _SCRAPER_MAP[platform]
        try:
            _scraper_instances[platform] = cls()
        except RuntimeError as e:
            logger.warning("Scraper %s disabled: %s", platform, e)
            _scraper_instances[platform] = None
    return _scraper_instances[platform]


async def scrape_all():
    logger.info("Starting scrape cycle")
    db = SessionLocal()
    analyzer = LLMAnalyzer()

    try:
        sources = db.query(Source).filter(Source.active == True).all()
        logger.info("Scraping %d active sources", len(sources))

        for source in sources:
            scraper = _get_scraper(source.platform)
            if scraper is None:
                continue
            try:
                posts = await scraper.fetch_posts(source.handle, limit=20)
                new_count = 0
                for scraped in posts:
                    if db.query(Post).filter(Post.external_id == scraped.external_id).first():
                        continue

                    # LLM analysis
                    try:
                        analysis = analyzer.analyze_post(
                            title=scraped.title,
                            body=scraped.body,
                            comment_samples=scraped.comment_texts,
                            platform=scraped.platform,
                        )
                    except Exception as e:
                        logger.warning("LLM analysis failed for %s: %s", scraped.external_id, e)
                        analysis = None

                    post = Post(
                        source_id=source.id,
                        external_id=scraped.external_id,
                        platform=source.platform,
                        url=scraped.url,
                        title=scraped.title,
                        body=scraped.body,
                        media_type=scraped.media_type,
                        published_at=scraped.published_at,
                        likes=scraped.likes,
                        comments=scraped.comments,
                        shares=scraped.shares,
                        views=scraped.views,
                        reactions_raw=scraped.reactions_raw,
                        topics=analysis.topics if analysis else None,
                        sentiment=analysis.sentiment if analysis else None,
                        sentiment_score=analysis.sentiment_score if analysis else None,
                        summary=analysis.summary if analysis else None,
                        analyzed_at=datetime.now(timezone.utc) if analysis else None,
                    )
                    db.add(post)
                    new_count += 1

                db.commit()
                logger.info("Source %s/%s: +%d new posts", source.platform, source.handle, new_count)

            except Exception as e:
                logger.error("Error scraping %s/%s: %s", source.platform, source.handle, e)
                db.rollback()

    finally:
        db.close()

    logger.info("Scrape cycle complete")


async def build_daily_report():
    logger.info("Building daily aggregate report")
    db = SessionLocal()
    analyzer = LLMAnalyzer()

    try:
        window_end = datetime.now(timezone.utc)
        window_start = window_end - timedelta(hours=24)

        posts = (
            db.query(Post)
            .filter(Post.published_at >= window_start, Post.published_at <= window_end)
            .all()
        )
        posts_data = [
            {
                "platform": p.platform.value if hasattr(p.platform, "value") else str(p.platform),
                "title": p.title,
                "body": p.body,
                "topics": p.topics,
                "sentiment": p.sentiment,
                "sentiment_score": p.sentiment_score,
                "likes": p.likes,
                "views": p.views,
                "comments": p.comments,
            }
            for p in posts
        ]

        report_data = analyzer.build_report(posts_data, window_start, window_end)
        platforms_used = list({p["platform"] for p in posts_data})

        report = AnalysisReport(
            window_start=window_start,
            window_end=window_end,
            platforms=platforms_used,
            top_topics=report_data.top_topics,
            sentiment_breakdown=report_data.sentiment_breakdown,
            narrative=report_data.narrative,
            model_used=report_data.model_used,
        )
        db.add(report)
        db.commit()
        logger.info("Daily report saved (id=%d)", report.id)

    except Exception as e:
        logger.error("Failed to build report: %s", e)
        db.rollback()
    finally:
        db.close()


async def main():
    scheduler = AsyncIOScheduler()

    scrape_interval = int(os.getenv("SCRAPE_INTERVAL_MINUTES", "60"))
    scheduler.add_job(scrape_all, "interval", minutes=scrape_interval, id="scrape_all")
    scheduler.add_job(build_daily_report, "cron", hour=7, minute=0, id="daily_report")

    scheduler.start()
    logger.info(
        "Scheduler started — scrape every %d min, daily report at 07:00 UTC", scrape_interval
    )

    # Run an immediate scrape on startup
    await scrape_all()

    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
