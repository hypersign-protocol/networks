from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Source, Platform

router = APIRouter(prefix="/sources", tags=["sources"])


class SourceCreate(BaseModel):
    platform: Platform
    handle: str
    display_name: str | None = None


class SourceOut(BaseModel):
    id: int
    platform: Platform
    handle: str
    display_name: str | None
    active: bool

    class Config:
        from_attributes = True


@router.get("/", response_model=list[SourceOut])
def list_sources(db: Session = Depends(get_db)):
    return db.query(Source).all()


@router.post("/", response_model=SourceOut, status_code=201)
def create_source(payload: SourceCreate, db: Session = Depends(get_db)):
    existing = (
        db.query(Source)
        .filter(Source.platform == payload.platform, Source.handle == payload.handle)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Source already exists")
    source = Source(**payload.model_dump())
    db.add(source)
    db.commit()
    db.refresh(source)
    return source


@router.delete("/{source_id}", status_code=204)
def delete_source(source_id: int, db: Session = Depends(get_db)):
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    db.delete(source)
    db.commit()


@router.patch("/{source_id}/toggle", response_model=SourceOut)
def toggle_source(source_id: int, db: Session = Depends(get_db)):
    source = db.get(Source, source_id)
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    source.active = not source.active
    db.commit()
    db.refresh(source)
    return source
