from typing import Annotated, List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import StampDefinition
from ..schemas import StampPublicOut

router = APIRouter(prefix="/api", tags=["public"])


@router.get("/stamps", response_model=List[StampPublicOut])
def list_active_stamps(db: Annotated[Session, Depends(get_db)]):
    return (
        db.query(StampDefinition)
        .filter(StampDefinition.is_active == True)  # noqa: E712
        .order_by(StampDefinition.created_at.asc())
        .all()
    )
