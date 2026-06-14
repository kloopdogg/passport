import uuid
from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import StampDefinition
from ..schemas import StampPublicOut
from ..storage import download_blob_with_type

router = APIRouter(prefix="/api", tags=["public"])


@router.get("/stamps", response_model=List[StampPublicOut])
def list_active_stamps(db: Annotated[Session, Depends(get_db)]):
    return (
        db.query(StampDefinition)
        .filter(StampDefinition.is_active == True)  # noqa: E712
        .order_by(StampDefinition.created_at.asc())
        .all()
    )


@router.get("/stamps/{stamp_id}/image")
def get_stamp_image(stamp_id: uuid.UUID, db: Annotated[Session, Depends(get_db)]):
    """Serve a stamp's PNG from blob storage.

    Public (badge art is non-sensitive) and looked up by id regardless of
    is_active, so stamps that were awarded then later deactivated still render.
    """
    stamp = db.query(StampDefinition).filter(StampDefinition.id == stamp_id).first()
    if stamp is None:
        raise HTTPException(status_code=404, detail="Stamp not found")
    try:
        data, content_type = download_blob_with_type(stamp.image_blob_path)
    except Exception:
        raise HTTPException(status_code=404, detail="Image not available")
    return Response(
        content=data,
        media_type=content_type or "image/png",
        headers={"Cache-Control": "public, max-age=86400"},
    )
