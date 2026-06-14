from typing import Annotated

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from ..auth import get_current_user
from ..card import generate_card
from ..db import get_db
from ..models import StampAward, StampRevocation, User
from ..schemas import AwardInPassport, PassportOut, UserOut
from ..tiers import get_tier

router = APIRouter(prefix="/api", tags=["passport"])


def _active_awards(db: Session, architect_id: str) -> list[StampAward]:
    return (
        db.query(StampAward)
        .outerjoin(StampRevocation, StampRevocation.award_id == StampAward.id)
        .filter(StampAward.architect_id == architect_id, StampRevocation.id == None)  # noqa: E711
        .order_by(StampAward.awarded_at.asc())
        .all()
    )


@router.get("/passport", response_model=PassportOut)
def get_own_passport(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    awards = _active_awards(db, current_user.id)
    count = len(awards)
    return PassportOut(
        architect=UserOut.model_validate(current_user),
        active_stamp_count=count,
        tier=get_tier(count),
        awards=[AwardInPassport.model_validate(a) for a in awards],
    )


@router.get("/passport/card")
def get_passport_card(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    awards = _active_awards(db, current_user.id)
    tier = get_tier(len(awards))

    stamp_images: list[bytes | None] = []
    for award in awards:
        try:
            from ..storage import download_blob
            stamp_images.append(download_blob(award.stamp.image_blob_path))
        except Exception:
            stamp_images.append(None)

    png = generate_card(
        architect_name=current_user.display_name,
        tier=tier,
        architect_id=str(current_user.id),
        stamp_images=stamp_images,
        work_location=current_user.work_location,
    )
    return Response(
        content=png,
        media_type="image/png",
        headers={"Content-Disposition": 'attachment; filename="passport.png"'},
    )
