from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ScrapedPost:
    external_id: str
    platform: str
    url: str
    title: Optional[str]
    body: Optional[str]
    media_type: str
    published_at: Optional[datetime]
    likes: int = 0
    comments: int = 0
    shares: int = 0
    views: int = 0
    reactions_raw: dict = field(default_factory=dict)
    comment_texts: list[str] = field(default_factory=list)


class BaseScraper(ABC):
    @abstractmethod
    async def fetch_posts(self, handle: str, limit: int = 20) -> list[ScrapedPost]:
        """Return recent posts for the given handle/channel."""
        ...
