import uuid
from datetime import datetime
from sqlalchemy import (
    Boolean, CheckConstraint, Column, DateTime, ForeignKey, String, Text
)
from sqlalchemy.dialects.mssql import UNIQUEIDENTIFIER
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


def _uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "User"

    id = Column(UNIQUEIDENTIFIER, primary_key=True, default=_uuid)
    entra_oid = Column(String(36), nullable=False, unique=True)
    email = Column(String(256), nullable=False)
    display_name = Column(String(256), nullable=False)
    role = Column(String(16), nullable=False)
    manager_id = Column(UNIQUEIDENTIFIER, ForeignKey("User.id"), nullable=True)
    work_location = Column(String(10), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    is_active = Column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint("role IN ('admin', 'manager', 'architect')", name="CHK_User_role"),
    )

    manager = relationship("User", remote_side="User.id", foreign_keys=[manager_id])
    direct_reports = relationship("User", foreign_keys=[manager_id], back_populates="manager")
    awards_received = relationship("StampAward", foreign_keys="StampAward.architect_id", back_populates="architect")
    awards_given = relationship("StampAward", foreign_keys="StampAward.awarded_by", back_populates="awarded_by_user")
    revocations = relationship("StampRevocation", back_populates="revoked_by_user")


class StampCategory(Base):
    __tablename__ = "StampCategory"

    id = Column(UNIQUEIDENTIFIER, primary_key=True, default=_uuid)
    name = Column(String(128), nullable=False)
    color_hex = Column(String(7), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    stamps = relationship("StampDefinition", back_populates="category")


class StampDefinition(Base):
    __tablename__ = "StampDefinition"

    id = Column(UNIQUEIDENTIFIER, primary_key=True, default=_uuid)
    category_id = Column(UNIQUEIDENTIFIER, ForeignKey("StampCategory.id"), nullable=False)
    title = Column(String(256), nullable=False)
    description = Column(Text, nullable=False)
    award_criteria = Column(Text, nullable=False)
    image_blob_path = Column(String(512), nullable=False)
    color_hex_override = Column(String(7), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    category = relationship("StampCategory", back_populates="stamps")
    awards = relationship("StampAward", back_populates="stamp")


class StampAward(Base):
    __tablename__ = "StampAward"

    id = Column(UNIQUEIDENTIFIER, primary_key=True, default=_uuid)
    architect_id = Column(UNIQUEIDENTIFIER, ForeignKey("User.id"), nullable=False)
    stamp_id = Column(UNIQUEIDENTIFIER, ForeignKey("StampDefinition.id"), nullable=False)
    awarded_by = Column(UNIQUEIDENTIFIER, ForeignKey("User.id"), nullable=False)
    verifier = Column(String(256), nullable=False)
    notes = Column(Text, nullable=True)
    awarded_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    architect = relationship("User", foreign_keys=[architect_id], back_populates="awards_received")
    awarded_by_user = relationship("User", foreign_keys=[awarded_by], back_populates="awards_given")
    stamp = relationship("StampDefinition", back_populates="awards")
    revocation = relationship("StampRevocation", back_populates="award", uselist=False)


class StampRevocation(Base):
    __tablename__ = "StampRevocation"

    id = Column(UNIQUEIDENTIFIER, primary_key=True, default=_uuid)
    award_id = Column(UNIQUEIDENTIFIER, ForeignKey("StampAward.id"), nullable=False)
    revoked_by = Column(UNIQUEIDENTIFIER, ForeignKey("User.id"), nullable=False)
    reason = Column(Text, nullable=False)
    revoked_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    award = relationship("StampAward", back_populates="revocation")
    revoked_by_user = relationship("User", back_populates="revocations")
