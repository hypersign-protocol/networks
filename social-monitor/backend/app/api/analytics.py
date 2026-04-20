from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, desc
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import AnalysisReport, Platform, Post

router = APIRouter(prefix="/analytics", tags=["analytics"])


class StatsOut(BaseModel):
    platform: str
    total_posts: int
    total_views: int
    total_likes: int
    total_comments: int
    total_shares: int
    avg_sentiment_score: Optional[float]


class ReportOut(BaseModel):
    id: int
    generated_at: datetime
    window_start: Optional[datetime]
    window_end: Optional[datetime]
    platforms: Optional[list]
    top_topics: Optional[list]
    sentiment_breakdown: Optional[dict]
    narrative: Optional[str]
    model_used: Optional[str]

    class Config:
        from_attributes = True


@router.get("/stats", response_model=list[StatsOut])
def platform_stats(
    since: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
):
    if since is None:
        since = datetime.now(timezone.utc) - timedelta(days=7)

    rows = (
        db.query(
            Post.platform,
            func.count(Post.id).label("total_posts"),
            func.sum(Post.views).label("total_views"),
            func.sum(Post.likes).label("total_likes"),
            func.sum(Post.comments).label("total_comments"),
            func.sum(Post.shares).label("total_shares"),
            func.avg(Post.sentiment_score).label("avg_sentiment_score"),
        )
        .filter(Post.published_at >= since)
        .group_by(Post.platform)
        .all()
    )

    return [
        StatsOut(
            platform=r.platform.value if hasattr(r.platform, "value") else str(r.platform),
            total_posts=r.total_posts or 0,
            total_views=r.total_views or 0,
            total_likes=r.total_likes or 0,
            total_comments=r.total_comments or 0,
            total_shares=r.total_shares or 0,
            avg_sentiment_score=round(r.avg_sentiment_score, 3) if r.avg_sentiment_score else None,
        )
        for r in rows
    ]


@router.get("/topics")
def top_topics(
    since: Optional[datetime] = Query(None),
    limit: int = Query(20, le=50),
    db: Session = Depends(get_db),
):
    if since is None:
        since = datetime.now(timezone.utc) - timedelta(days=7)
    posts = (
        db.query(Post.topics)
        .filter(Post.published_at >= since, Post.topics.isnot(None))
        .all()
    )
    counts: dict[str, int] = {}
    for (topics,) in posts:
        for t in (topics or []):
            counts[t] = counts.get(t, 0) + 1
    sorted_topics = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:limit]
    return [{"topic": t, "count": c} for t, c in sorted_topics]


@router.get("/sentiment")
def sentiment_over_time(
    platform: Optional[Platform] = Query(None),
    since: Optional[datetime] = Query(None),
    db: Session = Depends(get_db),
):
    if since is None:
        since = datetime.now(timezone.utc) - timedelta(days=14)
    q = db.query(Post).filter(
        Post.published_at >= since, Post.sentiment.isnot(None)
    )
    if platform:
        q = q.filter(Post.platform == platform)
    posts = q.order_by(Post.published_at).all()

    result = [
        {
            "date": p.published_at.strftime("%Y-%m-%d") if p.published_at else None,
            "sentiment": p.sentiment,
            "score": p.sentiment_score,
            "platform": p.platform.value if hasattr(p.platform, "value") else str(p.platform),
        }
        for p in posts
    ]
    return result


@router.get("/reports", response_model=list[ReportOut])
def list_reports(limit: int = Query(10, le=50), db: Session = Depends(get_db)):
    return (
        db.query(AnalysisReport)
        .order_by(desc(AnalysisReport.generated_at))
        .limit(limit)
        .all()
    )


@router.get("/reports/latest", response_model=ReportOut)
def latest_report(db: Session = Depends(get_db)):
    report = (
        db.query(AnalysisReport)
        .order_by(desc(AnalysisReport.generated_at))
        .first()
    )
    if not report:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="No reports yet")
    return report
