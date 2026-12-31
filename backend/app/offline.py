"""Ids made by the client and edits made while somebody else may have edited too. See
"Offline Sync" in the API contract."""
from typing import Any, Optional

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.i18n import error


def new_id(client_id) -> dict:
    """The keyword for a model: the client's id, or nothing so the default applies."""
    return {"id": str(client_id)} if client_id else {}


def stored(db: Session, model, client_id):
    """The object that already has this id, if the client gave one."""
    return db.get(model, str(client_id)) if client_id else None


def id_taken(lang: Optional[str]) -> HTTPException:
    return HTTPException(409, detail=error("ID_ALREADY_USED", lang))


def check_version(db: Session, obj, base_version: Optional[int], changes: dict[str, Any],
                  current, lang: Optional[str]) -> None:
    """Refuses an edit made on an outdated copy. `current` builds the object as the caller sees it.

    A resend of an edit that was stored, whose answer got lost, is not a conflict: everything
    it sends is already there.
    """
    if base_version is None:
        return
    # Locked until the commit, so two edits on the same version cannot both pass.
    db.refresh(obj, with_for_update=True)
    if obj.version == base_version:
        return
    if all(getattr(obj, field) == value for field, value in changes.items()):
        return
    raise HTTPException(409, detail={
        **error("VERSION_CONFLICT", lang),
        "current": jsonable_encoder(current()),
    })
