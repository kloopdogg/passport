from typing import Annotated

from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..models import User

router = APIRouter()


@router.get("/api/me")
def get_me(current_user: Annotated[User, Depends(get_current_user)]):
    return {
        "id": str(current_user.id),
        "email": current_user.email,
        "display_name": current_user.display_name,
        "role": current_user.role,
        "manager_id": str(current_user.manager_id) if current_user.manager_id else None,
        "is_active": current_user.is_active,
    }
