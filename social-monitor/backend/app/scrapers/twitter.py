import os
from datetime import datetime

import tweepy

from .base import BaseScraper, ScrapedPost


class TwitterScraper(BaseScraper):
    def __init__(self):
        bearer = os.getenv("TWITTER_BEARER_TOKEN")
        if not bearer:
            raise RuntimeError("TWITTER_BEARER_TOKEN env var not set")
        self._client = tweepy.Client(bearer_token=bearer, wait_on_rate_limit=True)

    async def fetch_posts(self, handle: str, limit: int = 20) -> list[ScrapedPost]:
        username = handle.lstrip("@")
        user_resp = self._client.get_user(
            username=username,
            user_fields=["id", "name", "username"],
        )
        if not user_resp.data:
            return []

        user_id = user_resp.data.id

        tweets_resp = self._client.get_users_tweets(
            id=user_id,
            max_results=min(limit, 100),
            tweet_fields=["created_at", "text", "public_metrics", "attachments"],
            expansions=["attachments.media_keys"],
            media_fields=["type", "view_count"],
        )
        if not tweets_resp.data:
            return []

        posts: list[ScrapedPost] = []
        for tweet in tweets_resp.data:
            metrics = tweet.public_metrics or {}
            posts.append(
                ScrapedPost(
                    external_id=str(tweet.id),
                    platform="twitter",
                    url=f"https://twitter.com/{username}/status/{tweet.id}",
                    title=None,
                    body=tweet.text,
                    media_type="text",
                    published_at=tweet.created_at,
                    likes=metrics.get("like_count", 0),
                    comments=metrics.get("reply_count", 0),
                    shares=metrics.get("retweet_count", 0) + metrics.get("quote_count", 0),
                    views=metrics.get("impression_count", 0),
                    reactions_raw=metrics,
                )
            )
        return posts
