"""
Verification Repository - CRUD operations for verifications
"""
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime

from app.db.models import Verification, VerificationImage, ExtractedData, LivenessResult
from app.core.models import VerificationStatus, DocumentType


class VerificationRepository:
    """Repository for verification-related database operations."""

    def __init__(self, db: Session):
        self.db = db

    # ========================================================================
    # Verification CRUD
    # ========================================================================

    def create_verification(self, document_type: Optional[DocumentType] = None) -> Verification:
        """Create a new verification record."""
        verification = Verification(
            status=VerificationStatus.PENDING,
            document_type=document_type
        )
        self.db.add(verification)
        self.db.commit()
        self.db.refresh(verification)
        return verification

    def get_verification(self, verification_id: str) -> Optional[Verification]:
        """Get verification by verification_id."""
        return (
            self.db.query(Verification)
            .filter(Verification.verification_id == verification_id)
            .first()
        )

    def update_status(self, verification_id: str, status: VerificationStatus) -> Optional[Verification]:
        """Update verification status."""
        verification = self.get_verification(verification_id)
        if verification:
            verification.status = status
            verification.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(verification)
        return verification

    def list_verifications(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[VerificationStatus] = None
    ) -> List[Verification]:
        """List verifications with optional filtering."""
        query = self.db.query(Verification)
        if status:
            query = query.filter(Verification.status == status)
        return query.order_by(Verification.created_at.desc()).offset(skip).limit(limit).all()

    # ========================================================================
    # Image Operations
    # ========================================================================

    def add_image(
        self,
        verification_id: str,
        image_type: DocumentType,
        file_path: str,
        original_filename: str = None,
        file_hash: str = None,
        content_type: str = None
    ) -> Optional[VerificationImage]:
        """Add an image to a verification."""
        verification = self.get_verification(verification_id)
        if not verification:
            return None

        # Update verification status
        verification.status = VerificationStatus.UPLOADED
        verification.updated_at = datetime.utcnow()

        image = VerificationImage(
            verification_id=verification_id,
            image_type=image_type,
            file_path=file_path,
            original_filename=original_filename,
            file_hash=file_hash,
            content_type=content_type
        )
        self.db.add(image)
        self.db.commit()
        self.db.refresh(image)
        return image

    def get_images(self, verification_id: str) -> List[VerificationImage]:
        """Get all images for a verification."""
        return (
            self.db.query(VerificationImage)
            .filter(VerificationImage.verification_id == verification_id)
            .all()
        )

    def get_image_by_type(self, verification_id: str, image_type: DocumentType) -> Optional[VerificationImage]:
        """Get a specific image type for a verification."""
        return (
            self.db.query(VerificationImage)
            .filter(
                VerificationImage.verification_id == verification_id,
                VerificationImage.image_type == image_type
            )
            .first()
        )

    # ========================================================================
    # Extracted Data Operations
    # ========================================================================

    def save_extracted_data(
        self,
        verification_id: str,
        data_type: str,
        json_data: dict,
        raw_ocr_text: str = None,
        ocr_confidence: float = 0.0
    ) -> Optional[ExtractedData]:
        """Save extracted OCR data."""
        verification = self.get_verification(verification_id)
        if not verification:
            return None

        # Update verification status
        verification.status = VerificationStatus.COMPLETED
        verification.updated_at = datetime.utcnow()

        # Remove existing extracted data if any
        existing = (
            self.db.query(ExtractedData)
            .filter(ExtractedData.verification_id == verification_id)
            .first()
        )
        if existing:
            self.db.delete(existing)

        extracted = ExtractedData(
            verification_id=verification_id,
            data_type=data_type,
            json_data=json_data,
            raw_ocr_text=raw_ocr_text,
            ocr_confidence=ocr_confidence
        )
        self.db.add(extracted)
        self.db.commit()
        self.db.refresh(extracted)
        return extracted

    def get_extracted_data(self, verification_id: str) -> Optional[ExtractedData]:
        """Get extracted data for a verification."""
        return (
            self.db.query(ExtractedData)
            .filter(ExtractedData.verification_id == verification_id)
            .first()
        )

    # ========================================================================
    # Liveness Result Operations
    # ========================================================================

    def save_liveness_result(
        self,
        verification_id: str,
        selfie_path: str,
        match_score: float,
        confidence: float,
        liveness_passed: bool
    ) -> Optional[LivenessResult]:
        """Save liveness check result."""
        verification = self.get_verification(verification_id)
        if not verification:
            return None

        # Remove existing result if any
        existing = (
            self.db.query(LivenessResult)
            .filter(LivenessResult.verification_id == verification_id)
            .first()
        )
        if existing:
            self.db.delete(existing)

        result = LivenessResult(
            verification_id=verification_id,
            selfie_path=selfie_path,
            match_score=match_score,
            confidence=confidence,
            liveness_passed=1 if liveness_passed else 0
        )
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        return result

    def get_liveness_result(self, verification_id: str) -> Optional[LivenessResult]:
        """Get liveness result for a verification."""
        return (
            self.db.query(LivenessResult)
            .filter(LivenessResult.verification_id == verification_id)
            .first()
        )

    # ========================================================================
    # Delete Operations
    # ========================================================================

    def delete_verification(self, verification_id: str) -> bool:
        """Delete a verification and all related data."""
        verification = self.get_verification(verification_id)
        if not verification:
            return False
        self.db.delete(verification)
        self.db.commit()
        return True
