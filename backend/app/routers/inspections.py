import math
from typing import Optional

from fastapi import Response, APIRouter, Header, HTTPException, Query

from app.access import Scope, hive_or_404
from app.deps import CurrentUser, DB
from app.i18n import error
from app.offline import check_version, id_taken, new_id, stored
from app.models import Hive, Inspection
from app.schemas import InspectionCreate, InspectionOut, InspectionUpdate, PaginatedResponse
from app.utils.scales import varroa_level_from_count

router = APIRouter(tags=["inspections"])


def _get_inspection_or_404(inspection_id: str, user, db: DB, lang):
    """Anybody who may work on the hive may work on its inspections, whoever recorded them."""
    insp = db.get(Inspection, inspection_id)
    if not insp:
        raise HTTPException(404, detail=error("INSPECTION_NOT_FOUND", lang))
    hive = db.get(Hive, insp.hive_id)
    if not hive or Scope(db, user).hive_access(hive) is None:
        raise HTTPException(404, detail=error("INSPECTION_NOT_FOUND", lang))
    return insp


@router.get("/hives/{hive_id}/inspections", response_model=PaginatedResponse)
def list_inspections(
    hive_id: str,
    current_user: CurrentUser,
    db: DB,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    accept_language: Optional[str] = Header(default=None),
):
    hive_or_404(db, current_user, hive_id, accept_language)
    q = db.query(Inspection).filter(Inspection.hive_id == hive_id).order_by(Inspection.date.desc())
    total = q.count()
    items = q.offset((page - 1) * per_page).limit(per_page).all()
    return PaginatedResponse(
        items=[InspectionOut.model_validate(i) for i in items],
        total=total,
        page=page,
        per_page=per_page,
        pages=math.ceil(total / per_page) if total else 0,
    )


@router.post("/hives/{hive_id}/inspections", response_model=InspectionOut, status_code=201)
def create_inspection(
    hive_id: str,
    body: InspectionCreate,
    current_user: CurrentUser,
    db: DB,
    response: Response,
    accept_language: Optional[str] = Header(default=None),
):
    hive_or_404(db, current_user, hive_id, accept_language)
    data = body.model_dump(exclude={"id"})

    replay = stored(db, Inspection, body.id)
    if replay:
        if (replay.hive_id, replay.created_by_id) != (hive_id, current_user.id):
            raise id_taken(accept_language)
        response.status_code = 200
        return InspectionOut.model_validate(replay)

    # An app that recorded this visit without a connection retries with the same
    # client_id; returning the stored inspection keeps the retry from duplicating it.
    client_id = data.get("client_id")
    if client_id:
        existing = (
            db.query(Inspection)
            .filter(Inspection.hive_id == hive_id, Inspection.client_id == client_id)
            .first()
        )
        if existing:
            response.status_code = 200
            return InspectionOut.model_validate(existing)

    # Older app builds still send a mite count; keep the level in step for them.
    if data.get("varroa_level") is None and data.get("varroa_count") is not None:
        data["varroa_level"] = varroa_level_from_count(data["varroa_count"])
    insp = Inspection(hive_id=hive_id, created_by_id=current_user.id, **new_id(body.id), **data)
    db.add(insp)
    db.commit()
    db.refresh(insp)
    return InspectionOut.model_validate(insp)


@router.get("/inspections/{inspection_id}", response_model=InspectionOut)
def get_inspection(
    inspection_id: str,
    current_user: CurrentUser,
    db: DB,
    accept_language: Optional[str] = Header(default=None),
):
    return InspectionOut.model_validate(
        _get_inspection_or_404(inspection_id, current_user, db, accept_language)
    )


@router.put("/inspections/{inspection_id}", response_model=InspectionOut)
def update_inspection(
    inspection_id: str,
    body: InspectionUpdate,
    current_user: CurrentUser,
    db: DB,
    accept_language: Optional[str] = Header(default=None),
):
    insp = _get_inspection_or_404(inspection_id, current_user, db, accept_language)
    changes = body.model_dump(exclude_unset=True, exclude={"base_version"})
    if "varroa_count" in changes and "varroa_level" not in changes:
        changes["varroa_level"] = varroa_level_from_count(changes["varroa_count"])
    check_version(db, insp, body.base_version, changes,
                  lambda: InspectionOut.model_validate(insp), accept_language)
    for field, value in changes.items():
        setattr(insp, field, value)
    db.commit()
    db.refresh(insp)
    return InspectionOut.model_validate(insp)


@router.delete("/inspections/{inspection_id}", status_code=204)
def delete_inspection(
    inspection_id: str,
    current_user: CurrentUser,
    db: DB,
    accept_language: Optional[str] = Header(default=None),
):
    insp = _get_inspection_or_404(inspection_id, current_user, db, accept_language)
    db.delete(insp)
    db.commit()
