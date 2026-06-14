from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..auth import require_manager
from ..db import get_db
from ..models import StampAward, StampDefinition, StampRevocation, User
from ..schemas import (
    ArchitectSummary,
    AwardCreate,
    AwardOut,
    PassportOut,
    RevokeBody,
    AwardInPassport,
    UserOut,
)
from ..tiers import get_tier

router = APIRouter(prefix="/api/manager", tags=["manager"])


def _active_award_count(db: Session, architect_id: str) -> int:
    return (
        db.query(StampAward)
        .outerjoin(StampRevocation, StampRevocation.award_id == StampAward.id)
        .filter(StampAward.architect_id == architect_id, StampRevocation.id == None)  # noqa: E711
        .count()
    )


def _active_awards(db: Session, architect_id: str) -> list[StampAward]:
    return (
        db.query(StampAward)
        .outerjoin(StampRevocation, StampRevocation.award_id == StampAward.id)
        .filter(StampAward.architect_id == architect_id, StampRevocation.id == None)  # noqa: E711
        .order_by(StampAward.awarded_at.asc())
        .all()
    )


@router.get("/architects", response_model=List[ArchitectSummary])
def list_architects(
    current_user: Annotated[User, Depends(require_manager)],
    db: Annotated[Session, Depends(get_db)],
):
    architects = (
        db.query(User)
        .filter(User.manager_id == current_user.id, User.is_active == True)  # noqa: E712
        .all()
    )
    result = []
    for arch in architects:
        count = _active_award_count(db, arch.id)
        result.append(
            ArchitectSummary(
                id=arch.id,
                display_name=arch.display_name,
                email=arch.email,
                active_stamp_count=count,
                tier=get_tier(count),
            )
        )
    return result


@router.get("/architects/{architect_id}/passport", response_model=PassportOut)
def get_architect_passport(
    architect_id: str,
    current_user: Annotated[User, Depends(require_manager)],
    db: Annotated[Session, Depends(get_db)],
):
    architect = db.query(User).filter(User.id == architect_id).first()
    if architect is None or str(architect.manager_id) != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    awards = _active_awards(db, architect_id)
    count = len(awards)
    return PassportOut(
        architect=UserOut.model_validate(architect),
        active_stamp_count=count,
        tier=get_tier(count),
        awards=[AwardInPassport.model_validate(a) for a in awards],
    )


@router.post("/awards", response_model=AwardOut, status_code=status.HTTP_201_CREATED)
def award_stamp(
    body: AwardCreate,
    current_user: Annotated[User, Depends(require_manager)],
    db: Annotated[Session, Depends(get_db)],
):
    architect = db.query(User).filter(User.id == body.architect_id).first()
    if architect is None or str(architect.manager_id) != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Architect not under this manager")

    stamp = db.query(StampDefinition).filter(StampDefinition.id == body.stamp_id).first()
    if stamp is None or not stamp.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stamp not found or inactive")

    award = StampAward(
        architect_id=body.architect_id,
        stamp_id=body.stamp_id,
        awarded_by=current_user.id,
        verifier=body.verifier,
        notes=body.notes,
    )
    db.add(award)
    db.commit()
    db.refresh(award)
    return award


@router.delete("/awards/{award_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_award(
    award_id: str,
    body: RevokeBody,
    current_user: Annotated[User, Depends(require_manager)],
    db: Annotated[Session, Depends(get_db)],
):
    award = db.query(StampAward).filter(StampAward.id == award_id).first()
    if award is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Award not found")

    architect = db.query(User).filter(User.id == award.architect_id).first()
    if architect is None or str(architect.manager_id) != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    revocation = StampRevocation(
        award_id=award_id,
        revoked_by=current_user.id,
        reason=body.reason,
    )
    db.add(revocation)
    db.commit()
