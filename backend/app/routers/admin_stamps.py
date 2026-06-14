from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ..auth import require_admin
from ..db import get_db
from ..models import StampDefinition, User
from ..schemas import StampOut, StampPatch
from ..storage import upload_blob

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/stamps", response_model=List[StampOut])
def list_stamps(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
):
    return db.query(StampDefinition).all()


@router.post("/stamps", response_model=StampOut, status_code=status.HTTP_201_CREATED)
def create_stamp(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    category_id: Annotated[str, Form()],
    title: Annotated[str, Form()],
    description: Annotated[str, Form()],
    award_criteria: Annotated[str, Form()],
    image: Annotated[UploadFile, File()],
    color_hex_override: Annotated[Optional[str], Form()] = None,
):
    data = image.file.read()
    blob_path = upload_blob(
        image.filename or "stamp.png",
        data,
        image.content_type or "image/png",
    )
    stamp = StampDefinition(
        category_id=category_id,
        title=title,
        description=description,
        award_criteria=award_criteria,
        image_blob_path=blob_path,
        color_hex_override=color_hex_override,
    )
    db.add(stamp)
    db.commit()
    db.refresh(stamp)
    return stamp


@router.patch("/stamps/{stamp_id}", response_model=StampOut)
def patch_stamp(
    stamp_id: str,
    body: StampPatch,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
):
    stamp = db.query(StampDefinition).filter(StampDefinition.id == stamp_id).first()
    if stamp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stamp not found")
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(stamp, field, value)
    db.commit()
    db.refresh(stamp)
    return stamp


@router.delete("/stamps/{stamp_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_stamp(
    stamp_id: str,
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
):
    stamp = db.query(StampDefinition).filter(StampDefinition.id == stamp_id).first()
    if stamp is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stamp not found")
    stamp.is_active = False
    db.commit()
