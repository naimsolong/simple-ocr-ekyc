"""
SQLAlchemy ORM Models for E-KYC Verification System
"""
from sqlalchemy import Column, String, DateTime, Text, ForeignKey, Enum, Float, Integer, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.db.database import Base
from app.core.models import VerificationStatus, DocumentType


def generate_uuid() -> str:
    return str(uuid.uuid4())


class Verification(Base):
    """Main verification record."""
    __tablename__ = "verification"

    id = Column(Integer, primary_key=True, autoincrement=True)
    verification_id = Column(String(36), unique=True, nullable=False, default=generate_uuid, index=True)
    status = Column(Enum(VerificationStatus), default=VerificationStatus.PENDING, nullable=False)
    document_type = Column(Enum(DocumentType), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    images = relationship("VerificationImage", back_populates="verification", cascade="all, delete-orphan")
    extracted_data = relationship("ExtractedData", back_populates="verification", cascade="all, delete-orphan")
    liveness_result = relationship("LivenessResult", back_populates="verification", uselist=False, cascade="all, delete-orphan")


class VerificationImage(Base):
    """Stores uploaded document images."""
    __tablename__ = "verification_image"

    id = Column(Integer, primary_key=True, autoincrement=True)
    verification_id = Column(String(36), ForeignKey("verifications.verification_id"), nullable=False, index=True)
    image_type = Column(Enum(DocumentType), nullable=False)  # ic_front, ic_back, passport
    file_path = Column(String(512), nullable=False)
    original_filename = Column(String(255), nullable=True)
    file_hash = Column(String(64), nullable=True)  # SHA-256 hash
    content_type = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    verification = relationship("Verification", back_populates="images")


class ExtractedData(Base):
    """Stores OCR extracted data."""
    __tablename__ = "extracted_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    verification_id = Column(String(36), ForeignKey("verifications.verification_id"), nullable=False, index=True)
    data_type = Column(String(20), nullable=False)  # "nric" or "passport"
    json_data = Column(JSON, nullable=False)  # Extracted fields as JSON
    raw_ocr_text = Column(Text, nullable=True)
    ocr_confidence = Column(Float, default=0.0)
    processed_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    verification = relationship("Verification", back_populates="extracted_data")


class LivenessResult(Base):
    """Stores liveness check results."""
    __tablename__ = "liveness_result"

    id = Column(Integer, primary_key=True, autoincrement=True)
    verification_id = Column(String(36), ForeignKey("verifications.verification_id"), nullable=False, unique=True, index=True)
    selfie_path = Column(String(512), nullable=True)
    match_score = Column(Float, default=0.0)
    confidence = Column(Float, default=0.0)
    liveness_passed = Column(Integer, nullable=False)  # 0 or 1 (SQLAlchemy bool quirk)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationship
    verification = relationship("Verification", back_populates="liveness_result")
