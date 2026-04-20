import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

import anthropic

MODEL = "claude-sonnet-4-6"


@dataclass
class PostAnalysis:
    topics: list[str]
    sentiment: str           # positive / neutral / negative
    sentiment_score: float   # -1.0 … +1.0
    summary: str


@dataclass
class AggregateReport:
    top_topics: list[dict]   # [{"topic": str, "count": int}]
    sentiment_breakdown: dict
    narrative: str
    model_used: str


class LLMAnalyzer:
    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY env var not set")
        self._client = anthropic.Anthropic(api_key=api_key)

    # ------------------------------------------------------------------
    # Single-post analysis
    # ------------------------------------------------------------------

    def analyze_post(
        self,
        title: Optional[str],
        body: Optional[str],
        comment_samples: list[str],
        platform: str,
    ) -> PostAnalysis:
        content_parts = []
        if title:
            content_parts.append(f"Title: {title}")
        if body:
            content_parts.append(f"Content: {body[:1500]}")
        if comment_samples:
            joined = "\n".join(f"- {c}" for c in comment_samples[:15])
            content_parts.append(f"Sample comments:\n{joined}")

        if not content_parts:
            return PostAnalysis(topics=[], sentiment="neutral", sentiment_score=0.0, summary="")

        prompt = f"""Analyze this {platform} post and its audience reactions.

{chr(10).join(content_parts)}

Respond with a JSON object (no markdown fences) with exactly these keys:
- "topics": array of 1-5 short topic strings (e.g. ["politics", "economy"])
- "sentiment": one of "positive", "neutral", "negative"
- "sentiment_score": float from -1.0 (very negative) to 1.0 (very positive)
- "summary": 1-2 sentence plain-language summary of what was posted and how the audience reacted
"""
        response = self._client.messages.create(
            model=MODEL,
            max_tokens=512,
            system="You are a social media analyst. Always respond with valid JSON only.",
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.content[0].text.strip()
        data = json.loads(raw)
        return PostAnalysis(
            topics=data.get("topics", []),
            sentiment=data.get("sentiment", "neutral"),
            sentiment_score=float(data.get("sentiment_score", 0.0)),
            summary=data.get("summary", ""),
        )

    # ------------------------------------------------------------------
    # Aggregate window report
    # ------------------------------------------------------------------

    def build_report(
        self,
        posts_data: list[dict],
        window_start: datetime,
        window_end: datetime,
    ) -> AggregateReport:
        """
        posts_data: list of dicts with keys platform, title, body, topics,
                    sentiment, sentiment_score, likes, views, comments.
        """
        if not posts_data:
            return AggregateReport(
                top_topics=[],
                sentiment_breakdown={"positive": 0, "neutral": 0, "negative": 0},
                narrative="No posts collected in this window.",
                model_used=MODEL,
            )

        # Build a compact digest to keep token count low
        digest_lines = []
        for i, p in enumerate(posts_data[:40], 1):
            snippet = (p.get("body") or p.get("title") or "")[:200]
            digest_lines.append(
                f"{i}. [{p['platform']}] topics={p.get('topics',[])} "
                f"sentiment={p.get('sentiment','?')} "
                f"views={p.get('views',0)} likes={p.get('likes',0)} | {snippet}"
            )

        prompt = f"""You are a social media intelligence analyst.

Time window: {window_start.strftime('%Y-%m-%d %H:%M')} – {window_end.strftime('%Y-%m-%d %H:%M')} UTC

Here are {len(posts_data)} posts collected across platforms:

{chr(10).join(digest_lines)}

Produce a JSON report (no markdown fences) with:
- "top_topics": array of up to 8 objects {{"topic": str, "count": int}} sorted by count descending
- "sentiment_breakdown": {{"positive": int, "neutral": int, "negative": int}}
- "narrative": 3-5 sentence executive summary of the main themes, tone, and notable audience reactions
"""
        response = self._client.messages.create(
            model=MODEL,
            max_tokens=1024,
            system="You are a social media analyst. Always respond with valid JSON only.",
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.content[0].text.strip()
        data = json.loads(raw)
        return AggregateReport(
            top_topics=data.get("top_topics", []),
            sentiment_breakdown=data.get(
                "sentiment_breakdown", {"positive": 0, "neutral": 0, "negative": 0}
            ),
            narrative=data.get("narrative", ""),
            model_used=MODEL,
        )
