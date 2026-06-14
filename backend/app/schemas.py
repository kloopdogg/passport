from __future__ import annotations

import uuid as _uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    entra_oid: str
    email: str
    display_name: str
    role: str
    manager_id: Optional[_uuid.UUID] = None
    is_active: bool
    created_at: datetime


class UserCreate(BaseModel):
    entra_oid: str
    email: str
    display_name: str
    role: str
    manager_id: Optional[str] = None


class UserPatch(BaseModel):
    role: Optional[str] = None
    manager_id: Optional[str] = None
    is_active: Optional[bool] = None


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    name: str
    color_hex: str
    created_at: datetime


class CategoryCreate(BaseModel):
    name: str
    color_hex: str


class CategoryPatch(BaseModel):
    name: Optional[str] = None
    color_hex: Optional[str] = None


class StampOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    category_id: _uuid.UUID
    title: str
    description: str
    award_criteria: str
    image_blob_path: str
    color_hex_override: Optional[str] = None
    is_active: bool
    created_at: datetime


class StampPatch(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    award_criteria: Optional[str] = None
    color_hex_override: Optional[str] = None
    is_active: Optional[bool] = None


# --- Public schemas ---

class CategoryInStampPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    name: str
    color_hex: str


class StampPublicOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    category_id: _uuid.UUID
    title: str
    description: str
    award_criteria: str
    image_blob_path: str
    color_hex_override: Optional[str] = None
    created_at: datetime
    category: CategoryInStampPublic


# --- Manager schemas ---

class CategoryInStamp(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    name: str
    color_hex: str


class StampInPassport(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    title: str
    description: str
    image_blob_path: str
    color_hex_override: Optional[str] = None
    category: CategoryInStamp


class AwardInPassport(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    stamp: StampInPassport
    verifier: str
    notes: Optional[str] = None
    awarded_at: datetime
    awarded_by: _uuid.UUID


class PassportOut(BaseModel):
    architect: UserOut
    active_stamp_count: int
    tier: dict
    awards: list[AwardInPassport]


class ArchitectSummary(BaseModel):
    id: _uuid.UUID
    display_name: str
    email: str
    active_stamp_count: int
    tier: dict


class AwardCreate(BaseModel):
    architect_id: str
    stamp_id: str
    verifier: str
    notes: Optional[str] = None


class AwardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: _uuid.UUID
    architect_id: _uuid.UUID
    stamp_id: _uuid.UUID
    awarded_by: _uuid.UUID
    verifier: str
    notes: Optional[str] = None
    awarded_at: datetime


class RevokeBody(BaseModel):
    reason: str
