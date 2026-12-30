"""Everything the caller may see, in pages, for the apps' copy of it. See "Offline Sync" in the
API contract."""
import base64
import binascii
from typing import Optional

from fastapi import APIRouter, Header, HTTPException, Query
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import selectinload

from app.access import Scope
from app.deps import CurrentUser, DB
from app.i18n import error
from app.models import Apiary, FieldDefinition, Hive, HiveMove, Inspection, PlannedTreatment, QrToken
from app.routers import apiaries, hives, moves, treatments
from app.schemas import FieldDefinitionOut, InspectionOut, SyncSnapshot

router = APIRouter(prefix="/sync", tags=["sync"])


def _sections(db: DB, user):
    """Per list of the answer: the query, the column it is paged by, and how a row is shown."""
    scope = Scope(db, user)
    visible_hives = select(Hive.id).where(scope.hive_filter())
    visible_apiaries = select(Apiary.id).where(scope.apiary_filter())
    return [
        ("apiaries",
         db.query(Apiary).filter(scope.apiary_filter())
         .options(selectinload(Apiary.hives), selectinload(Apiary.user)),
         Apiary.id, lambda a: apiaries._to_out(a, scope)),
        ("hives",
         db.query(Hive).filter(scope.hive_filter())
         .options(selectinload(Hive.inspections), selectinload(Hive.apiary)),
         Hive.id, lambda h: hives._hive_out(h, scope.hive_access(h))),
        ("inspections",
         db.query(Inspection).filter(Inspection.hive_id.in_(visible_hives))
         .options(selectinload(Inspection.created_by)),
         Inspection.id, InspectionOut.model_validate),
        ("treatments",
         treatments.visible_treatments(db, scope)
         .options(selectinload(PlannedTreatment.hive).selectinload(Hive.apiary),
                  selectinload(PlannedTreatment.apiary),
                  selectinload(PlannedTreatment.created_by)),
         PlannedTreatment.id, treatments.out),
        ("field_definitions",
         db.query(FieldDefinition).filter(or_(
             and_(FieldDefinition.scope == "user", FieldDefinition.user_id == user.id),
             and_(FieldDefinition.scope == "apiary", FieldDefinition.apiary_id.in_(visible_apiaries)),
         )),
         FieldDefinition.id, FieldDefinitionOut.model_validate),
        ("moves",
         db.query(HiveMove).filter(HiveMove.hive_id.in_(visible_hives))
         .options(selectinload(HiveMove.hive), selectinload(HiveMove.created_by)),
         HiveMove.id, moves._out),
        # The codes printed and not yet on a hive, so one can be attached without a connection.
        ("qr_tokens",
         db.query(QrToken).filter(QrToken.user_id == user.id, ~QrToken.hive.has()),
         QrToken.token, lambda q: q.token),
    ]


def _cursor(section: str, last: str) -> str:
    return base64.urlsafe_b64encode(f"{section}:{last}".encode()).decode()


@router.get("/snapshot", response_model=SyncSnapshot)
def snapshot(
    current_user: CurrentUser,
    db: DB,
    limit: int = Query(500, ge=1, le=1000),
    cursor: Optional[str] = Query(default=None, max_length=200),
    accept_language: Optional[str] = Header(default=None),
):
    sections = _sections(db, current_user)
    start, after = 0, None
    if cursor:
        try:
            name, after = base64.urlsafe_b64decode(cursor.encode()).decode().split(":", 1)
            start = [s[0] for s in sections].index(name)
        except (ValueError, binascii.Error):
            raise HTTPException(422, detail=error("INVALID_CURSOR", accept_language))

    page: dict = {}
    room = limit
    # Paged by id, not by offset: a row added or removed while the client reads must not push
    # another one past it, which the client would take for deleted.
    for index in range(start, len(sections)):
        name, query, key, show = sections[index]
        if index == start and after:
            query = query.filter(key > after)
        rows = query.order_by(key).limit(room + 1).all()
        more = len(rows) > room
        rows = rows[:room]
        page[name] = [show(row) for row in rows]
        room -= len(rows)
        if more:
            # An empty last part means: this list has not been started.
            page["next_cursor"] = _cursor(name, getattr(rows[-1], key.key) if rows else "")
            break
    return SyncSnapshot(**page)
