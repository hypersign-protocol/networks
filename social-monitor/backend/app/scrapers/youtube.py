import os
from datetime import datetime, timezone
from typing import Optional

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .base import BaseScraper, ScrapedPost


class YouTubeScraper(BaseScraper):
    def __init__(self):
        api_key = os.getenv("YOUTUBE_API_KEY")
        if not api_key:
            raise RuntimeError("YOUTUBE_API_KEY env var not set")
        self._yt = build("youtube", "v3", developerKey=api_key)

    def _resolve_channel_id(self, handle: str) -> Optional[str]:
        """Accept channel ID, @handle, or custom URL slug."""
        if handle.startswith("UC"):
            return handle
        query = handle.lstrip("@")
        resp = (
            self._yt.search()
            .list(part="snippet", q=query, type="channel", maxResults=1)
            .execute()
        )
        items = resp.get("items", [])
        if not items:
            return None
        return items[0]["snippet"]["channelId"]

    async def fetch_posts(self, handle: str, limit: int = 20) -> list[ScrapedPost]:
        channel_id = self._resolve_channel_id(handle)
        if not channel_id:
            return []

        search_resp = (
            self._yt.search()
            .list(
                part="id,snippet",
                channelId=channel_id,
                type="video",
                order="date",
                maxResults=min(limit, 50),
            )
            .execute()
        )

        video_ids = [
            item["id"]["videoId"]
            for item in search_resp.get("items", [])
            if item["id"].get("videoId")
        ]
        if not video_ids:
            return []

        stats_resp = (
            self._yt.videos()
            .list(part="statistics,snippet", id=",".join(video_ids))
            .execute()
        )

        posts: list[ScrapedPost] = []
        for item in stats_resp.get("items", []):
            snippet = item["snippet"]
            stats = item.get("statistics", {})
            published_raw = snippet.get("publishedAt")
            published_at = (
                datetime.fromisoformat(published_raw.replace("Z", "+00:00"))
                if published_raw
                else None
            )
            posts.append(
                ScrapedPost(
                    external_id=item["id"],
                    platform="youtube",
                    url=f"https://www.youtube.com/watch?v={item['id']}",
                    title=snippet.get("title"),
                    body=snippet.get("description", "")[:2000],
                    media_type="video",
                    published_at=published_at,
                    likes=int(stats.get("likeCount", 0)),
                    comments=int(stats.get("commentCount", 0)),
                    views=int(stats.get("viewCount", 0)),
                    reactions_raw=stats,
                )
            )

        # Fetch top comments for the first post (quota-friendly)
        if posts:
            posts[0].comment_texts = self._fetch_top_comments(video_ids[0])

        return posts

    def _fetch_top_comments(self, video_id: str, max_results: int = 20) -> list[str]:
        try:
            resp = (
                self._yt.commentThreads()
                .list(
                    part="snippet",
                    videoId=video_id,
                    maxResults=max_results,
                    order="relevance",
                )
                .execute()
            )
            return [
                item["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
                for item in resp.get("items", [])
            ]
        except HttpError:
            return []
