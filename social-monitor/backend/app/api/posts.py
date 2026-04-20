from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import desc
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Platform, Post

router = APIRouter(prefix="/posts", tags=["posts"])


class PostOut(BaseModel):
    id: int
    source_id: int
    external_id: str
    platform: Platform
    url: Optional[str]
    title: Optional[str]
    body: Optional[str]
    media_type: Optional[str]
    published_at: Optional[datetime]
    scraped_at: Optional[datetime]
    likes: int
    comments: int
    shares: int
    views: int
    topics: Optional[list]
    sentiment: Optional[str]
    sentiment_score: Optional[float]
    summary: Optional[str]

    class Config:
        from_attributes = True


@router.get("/", response_model=list[PostOut])
def list_posts(
    platform: Optional[Platform] = Query(None),
    source_id: Optional[int] = Query(None),
    since: Optional[datetime] = Query(None),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Post).order_by(desc(Post.published_at))
    if platform:
        q = q.filter(Post.platform == platform)
    if source_id:
        q = q.filter(Post.source_id == source_id)
    if since:
        q = q.filter(Post.published_at >= since)
    return q.limit(limit).all()
