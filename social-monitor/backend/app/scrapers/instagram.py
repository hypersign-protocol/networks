import os
from datetime import datetime, timezone

from instagrapi import Client
from instagrapi.exceptions import LoginRequired

from .base import BaseScraper, ScrapedPost

_MEDIA_TYPE_MAP = {1: "photo", 2: "video", 8: "album"}


class InstagramScraper(BaseScraper):
    def __init__(self):
        self._username = os.getenv("INSTAGRAM_USERNAME")
        self._password = os.getenv("INSTAGRAM_PASSWORD")
        if not self._username or not self._password:
            raise RuntimeError("INSTAGRAM_USERNAME / INSTAGRAM_PASSWORD env vars not set")
        self._client = Client()
        self._logged_in = False

    def _ensure_login(self):
        if not self._logged_in:
            self._client.login(self._username, self._password)
            self._logged_in = True

    async def fetch_posts(self, handle: str, limit: int = 20) -> list[ScrapedPost]:
        self._ensure_login()
        username = handle.lstrip("@")
        user_id = self._client.user_id_from_username(username)
        medias = self._client.user_medias(user_id, amount=limit)

        posts: list[ScrapedPost] = []
        for media in medias:
            published_at = media.taken_at
            if published_at and published_at.tzinfo is None:
                published_at = published_at.replace(tzinfo=timezone.utc)

            posts.append(
                ScrapedPost(
                    external_id=str(media.pk),
                    platform="instagram",
                    url=str(media.thumbnail_url or ""),
                    title=None,
                    body=(media.caption_text or "")[:3000],
                    media_type=_MEDIA_TYPE_MAP.get(media.media_type, "photo"),
                    published_at=published_at,
                    likes=media.like_count or 0,
                    comments=media.comment_count or 0,
                    views=media.view_count or 0,
                    reactions_raw={},
                )
            )
        return posts
