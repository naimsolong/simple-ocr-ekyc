"""
Upload Route - Handle document image uploads
POST /api/v1/upload
"""
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.repositories.verification import VerificationRepository
from app.core.models import (
    UploadResponse,
    DocumentType,
    VerificationStatus,
    generate_verification_id
)
from app.api.deps import validate_upload_file, save_upload_file
from app.config import settings

import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    document_type: DocumentType,
    file: UploadFile = Depends(validate_upload_file),
    db: Session = Depends(get_db)
):
    """
    Upload a document image for verification.

    Args:
        document_type: Type of document (ic_front, ic_back, passport)
        file: Uploaded image file

    Returns:
        UploadResponse with verification_id
    """
    repo = VerificationRepository(db)

    try:
        # Generate verification ID
        verification_id = generate_verification_id()

        # Save file
        file_path, original_filename = save_upload_file(
            file,
            verification_id,
            document_type.value
        )

        # Create or update verification record
        verification = repo.get_verification(verification_id)

        if not verification:
            # Create new verification
            verification = repo.create_verification(document_type=document_type)

        # Add image to verification
        image_record = repo.add_image(
            verification_id=verification.verification_id,
            image_type=document_type,
            file_path=file_path,
            original_filename=original_filename,
            content_type=file.content_type
        )

        if not image_record:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save image record"
            )

        logger.info(
            f"Document uploaded: verification_id={verification.verification_id}, "
            f"type={document_type.value}, file={original_filename}"
        )

        return UploadResponse(
            verification_id=verification.verification_id,
            status="uploaded",
            message=f"Document uploaded successfully. Type: {document_type.value}"
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Upload failed: {str(e)}"
        )
