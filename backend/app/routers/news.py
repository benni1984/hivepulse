"""News written in the admin editor, read by the public news page (#614).

Publishing a news entry used to mean a pull request and a deployment. Here it is a form.
"""
from datetime import date, datetime
from typing import List, Literal

from fastapi import APIRouter, HTTPException, Response, status
from pydantic import BaseModel, Field

from app.deps import CurrentAdmin, DB
from app.i18n import error
from app.models import NewsEntry

LOCALES = ("en", "de", "fr", "es", "pl")

public_router = APIRouter(prefix="/public/news", tags=["public"])
admin_router = APIRouter(prefix="/admin/news", tags=["admin"])


class NewsText(BaseModel):
    title: str = Field("", max_length=200)
    body: str = Field("", max_length=20000)


class NewsTexts(BaseModel):
    en: NewsText = Field(default_factory=NewsText)
    de: NewsText = Field(default_factory=NewsText)
    fr: NewsText = Field(default_factory=NewsText)
    es: NewsText = Field(default_factory=NewsText)
    pl: NewsText = Field(default_factory=NewsText)


class NewsIn(BaseModel):
    date: date
    tag: Literal["feature", "fix", "design", "release", "privacy"]
    text: NewsTexts
    published: bool = False


class NewsOut(BaseModel):
    id: str
    date: date
    tag: str
    text: NewsTexts


class AdminNewsOut(NewsOut):
    published: bool
    updated_at: datetime


def _require_complete(body: NewsIn) -> None:
    """A published entry has a title and a text in every language; a draft need not.

    A missing language would not fail anywhere: the reader would just get an empty card.
    """
    if not body.published:
        return
    for locale in LOCALES:
        text = getattr(body.text, locale)
        if not text.title.strip() or not text.body.strip():
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail=error("NEWS_INCOMPLETE"))


def _newest_first(query):
    return query.order_by(NewsEntry.date.desc(), NewsEntry.created_at.desc())


def _get(db, news_id: str) -> NewsEntry:
    entry = db.get(NewsEntry, news_id)
    if entry is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=error("NEWS_NOT_FOUND"))
    return entry


@public_router.get("", response_model=List[NewsOut])
def published_news(db: DB):
    entries = _newest_first(db.query(NewsEntry).filter(NewsEntry.published.is_(True))).all()
    return [NewsOut(id=e.id, date=e.date, tag=e.tag, text=e.text) for e in entries]


def _admin_out(e: NewsEntry) -> AdminNewsOut:
    return AdminNewsOut(
        id=e.id, date=e.date, tag=e.tag, text=e.text, published=e.published, updated_at=e.updated_at,
    )


@admin_router.get("", response_model=List[AdminNewsOut])
def all_news(admin: CurrentAdmin, db: DB):
    return [_admin_out(e) for e in _newest_first(db.query(NewsEntry)).all()]


@admin_router.post("", response_model=AdminNewsOut, status_code=status.HTTP_201_CREATED)
def create_news(body: NewsIn, admin: CurrentAdmin, db: DB):
    _require_complete(body)
    entry = NewsEntry(date=body.date, tag=body.tag, text=body.text.model_dump(), published=body.published)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _admin_out(entry)


@admin_router.put("/{news_id}", response_model=AdminNewsOut)
def update_news(news_id: str, body: NewsIn, admin: CurrentAdmin, db: DB):
    entry = _get(db, news_id)
    _require_complete(body)
    entry.date = body.date
    entry.tag = body.tag
    entry.text = body.text.model_dump()
    entry.published = body.published
    db.commit()
    db.refresh(entry)
    return _admin_out(entry)


@admin_router.delete("/{news_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_news(news_id: str, admin: CurrentAdmin, db: DB):
    db.delete(_get(db, news_id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
