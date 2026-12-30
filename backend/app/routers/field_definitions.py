from typing import Optional
from fastapi import APIRouter, Header, HTTPException, Response
from app.access import apiary_or_404
from app.deps import CurrentUser, DB
from app.i18n import error
from app.offline import check_version, id_taken, new_id, stored
from app.models import FieldDefinition, User
from app.schemas import FieldDefinitionCreate, FieldDefinitionOut, FieldDefinitionUpdate
from app import limits

router = APIRouter(tags=["field-definitions"])


def _get_apiary_fd_or_404(fd_id: str, apiary_id: str, db: DB, lang):
    """An apiary's own field belongs to the apiary, not to whoever happened to create it, so
    everybody who may edit the apiary may edit its fields."""
    fd = db.get(FieldDefinition, fd_id)
    if not fd or fd.scope != "apiary" or fd.apiary_id != apiary_id:
        raise HTTPException(404, detail=error("FIELD_DEFINITION_NOT_FOUND", lang))
    return fd


def _get_fd_or_404(fd_id: str, user_id: str, db: DB, lang):
    fd = db.get(FieldDefinition, fd_id)
    if not fd or fd.user_id != user_id:
        raise HTTPException(404, detail=error("FIELD_DEFINITION_NOT_FOUND", lang))
    return fd


def _replayed(db: DB, user_id: str, client_id, apiary_id: Optional[str], response: Response, lang):
    fd = stored(db, FieldDefinition, client_id)
    if fd is None:
        return None
    if fd.user_id != user_id or fd.apiary_id != apiary_id:
        raise id_taken(lang)
    response.status_code = 200
    return fd


def _apply(db: DB, fd: FieldDefinition, body: FieldDefinitionUpdate, lang):
    changes = body.model_dump(exclude_unset=True, exclude={"base_version"})
    check_version(db, fd, body.base_version, changes,
                  lambda: FieldDefinitionOut.model_validate(fd), lang)
    for field, value in changes.items():
        setattr(fd, field, value)
    db.commit()
    db.refresh(fd)
    return fd


# User-scope

@router.get("/field-definitions", response_model=list[FieldDefinitionOut])
def list_user_field_definitions(current_user: CurrentUser, db: DB):
    return db.query(FieldDefinition).filter(
        FieldDefinition.user_id == current_user.id,
        FieldDefinition.scope == "user",
    ).order_by(FieldDefinition.sort_order).all()


@router.post("/field-definitions", response_model=FieldDefinitionOut, status_code=201)
def create_user_field_definition(
    body: FieldDefinitionCreate,
    current_user: CurrentUser,
    db: DB,
    response: Response,
    accept_language: Optional[str] = Header(default=None),
):
    replay = _replayed(db, current_user.id, body.id, None, response, accept_language)
    if replay:
        return replay
    limits.require_supporter(current_user, accept_language)
    fd = FieldDefinition(
        **new_id(body.id),
        user_id=current_user.id,
        scope="user",
        apiary_id=None,
        **body.model_dump(exclude={"id"}),
    )
    db.add(fd)
    db.commit()
    db.refresh(fd)
    return fd


@router.put("/field-definitions/{fd_id}", response_model=FieldDefinitionOut)
def update_user_field_definition(
    fd_id: str,
    body: FieldDefinitionUpdate,
    current_user: CurrentUser,
    db: DB,
    accept_language: Optional[str] = Header(default=None),
):
    fd = _get_fd_or_404(fd_id, current_user.id, db, accept_language)
    return _apply(db, fd, body, accept_language)


@router.delete("/field-definitions/{fd_id}", status_code=204)
def delete_user_field_definition(
    fd_id: str,
    current_user: CurrentUser,
    db: DB,
    accept_language: Optional[str] = Header(default=None),
):
    fd = _get_fd_or_404(fd_id, current_user.id, db, accept_language)
    db.delete(fd)
    db.commit()


# Apiary-scope

@router.get("/apiaries/{apiary_id}/field-definitions", response_model=list[FieldDefinitionOut])
def list_apiary_field_definitions(
    apiary_id: str,
    current_user: CurrentUser,
    db: DB,
    accept_language: Optional[str] = Header(default=None),
):
    apiary_or_404(db, current_user, apiary_id, accept_language)
    return db.query(FieldDefinition).filter(
        FieldDefinition.apiary_id == apiary_id,
        FieldDefinition.scope == "apiary",
    ).order_by(FieldDefinition.sort_order).all()


@router.post("/apiaries/{apiary_id}/field-definitions", response_model=FieldDefinitionOut, status_code=201)
def create_apiary_field_definition(
    apiary_id: str,
    body: FieldDefinitionCreate,
    current_user: CurrentUser,
    db: DB,
    response: Response,
    accept_language: Optional[str] = Header(default=None),
):
    apiary, _, _ = apiary_or_404(db, current_user, apiary_id, accept_language, need="edit")
    replay = _replayed(db, current_user.id, body.id, apiary_id, response, accept_language)
    if replay:
        return replay
    # The *owner's* subscription, not the caller's. A collaborator was invited onto this apiary by
    # somebody who is paying; making them buy their own to add a field would be charging twice for
    # one apiary, and it would make "working together" mean "working together, separately" (#478).
    limits.require_supporter(db.get(User, apiary.user_id) or current_user, accept_language)
    fd = FieldDefinition(
        **new_id(body.id),
        user_id=current_user.id,
        scope="apiary",
        apiary_id=apiary_id,
        **body.model_dump(exclude={"id"}),
    )
    db.add(fd)
    db.commit()
    db.refresh(fd)
    return fd


@router.put("/apiaries/{apiary_id}/field-definitions/{fd_id}", response_model=FieldDefinitionOut)
def update_apiary_field_definition(
    apiary_id: str,
    fd_id: str,
    body: FieldDefinitionUpdate,
    current_user: CurrentUser,
    db: DB,
    accept_language: Optional[str] = Header(default=None),
):
    apiary_or_404(db, current_user, apiary_id, accept_language, need="edit")
    fd = _get_apiary_fd_or_404(fd_id, apiary_id, db, accept_language)
    return _apply(db, fd, body, accept_language)


@router.delete("/apiaries/{apiary_id}/field-definitions/{fd_id}", status_code=204)
def delete_apiary_field_definition(
    apiary_id: str,
    fd_id: str,
    current_user: CurrentUser,
    db: DB,
    accept_language: Optional[str] = Header(default=None),
):
    apiary_or_404(db, current_user, apiary_id, accept_language, need="edit")
    fd = _get_apiary_fd_or_404(fd_id, apiary_id, db, accept_language)
    db.delete(fd)
    db.commit()
