import os
from datetime import datetime, timezone

from telethon import TelegramClient
from telethon.tl.functions.channels import GetFullChannelRequest
from telethon.tl.types import MessageMediaPhoto, MessageMediaDocument

from .base import BaseScraper, ScrapedPost


class TelegramScraper(BaseScraper):
    def __init__(self):
        self._api_id = int(os.getenv("TELEGRAM_API_ID", "0"))
        self._api_hash = os.getenv("TELEGRAM_API_HASH", "")
        if not self._api_id or not self._api_hash:
            raise RuntimeError("TELEGRAM_API_ID / TELEGRAM_API_HASH env vars not set")
        self._client = TelegramClient("social_monitor_session", self._api_id, self._api_hash)

    def _media_type(self, message) -> str:
        if isinstance(message.media, MessageMediaPhoto):
            return "photo"
        if isinstance(message.media, MessageMediaDocument):
            return "video" if message.video else "document"
        return "text"

    async def fetch_posts(self, handle: str, limit: int = 20) -> list[ScrapedPost]:
        await self._client.start()
        entity = await self._client.get_entity(handle)

        posts: list[ScrapedPost] = []
        async for message in self._client.iter_messages(entity, limit=limit):
            if not message.text and not message.media:
                continue

            reactions_raw: dict = {}
            if message.reactions:
                reactions_raw = {
                    r.reaction.emoticon: r.count
                    for r in message.reactions.results
                    if hasattr(r.reaction, "emoticon")
                }
            total_reactions = sum(reactions_raw.values())

            posts.append(
                ScrapedPost(
                    external_id=f"{handle}_{message.id}",
                    platform="telegram",
                    url=f"https://t.me/{handle.lstrip('@')}/{message.id}",
                    title=None,
                    body=(message.text or "")[:3000],
                    media_type=self._media_type(message),
                    published_at=message.date,
                    views=message.views or 0,
                    likes=total_reactions,
                    comments=message.replies.replies if message.replies else 0,
                    shares=message.forwards or 0,
                    reactions_raw=reactions_raw,
                )
            )
        return posts
