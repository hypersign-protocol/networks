import os
from datetime import datetime, timezone

from TikTokApi import TikTokApi

from .base import BaseScraper, ScrapedPost


class TikTokScraper(BaseScraper):
    def __init__(self):
        self._ms_token = os.getenv("TIKTOK_MS_TOKEN", "")

    async def fetch_posts(self, handle: str, limit: int = 20) -> list[ScrapedPost]:
        username = handle.lstrip("@")
        posts: list[ScrapedPost] = []

        async with TikTokApi() as api:
            await api.create_sessions(
                ms_tokens=[self._ms_token] if self._ms_token else None,
                num_sessions=1,
                sleep_after=3,
            )
            user = api.user(username=username)
            async for video in user.videos(count=limit):
                stats = video.stats or {}
                created_time = video.create_time
                if isinstance(created_time, (int, float)):
                    created_time = datetime.fromtimestamp(created_time, tz=timezone.utc)

                posts.append(
                    ScrapedPost(
                        external_id=str(video.id),
                        platform="tiktok",
                        url=f"https://www.tiktok.com/@{username}/video/{video.id}",
                        title=None,
                        body=(video.desc or "")[:3000],
                        media_type="video",
                        published_at=created_time,
                        likes=stats.get("diggCount", 0),
                        comments=stats.get("commentCount", 0),
                        shares=stats.get("shareCount", 0),
                        views=stats.get("playCount", 0),
                        reactions_raw=stats,
                    )
                )
        return posts
