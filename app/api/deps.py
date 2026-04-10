"""
API Dependencies - FastAPI dependencies for route handlers
"""
from pathlib import Path
from typing import Generator
from fastapi import Depends, UploadFile, File, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.repositories.verification import VerificationRepository
from app.core.security import (
    is_allowed_file,
    validate_file_content_type,
    calculate_file_hash,
    generate_unique_filename,
    get_file_size_mb
)
from app.config import settings

import logging

logger = logging.getLogger(__name__)


# ============================================================================
# Database Dependencies
# ============================================================================

def get_verification_repository(
    db: Session = Depends(get_db)
) -> VerificationRepository:
    """Dependency to get verification repository."""
    return VerificationRepository(db)


# ============================================================================
# File Validation Dependencies
# ============================================================================

async def validate_upload_file(
    file: UploadFile = File(...)
) -> UploadFile:
    """
    Validate uploaded file.

    Raises:
        HTTPException: If file is invalid
    """
    # Check filename exists
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No filename provided"
        )

    # Check file extension
    if not is_allowed_file(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed: {', '.join(['.jpg', '.png', '.webp'])}"
        )

    # Check content type if provided
    if file.content_type:
        if not validate_file_content_type(file.content_type):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Content type {file.content_type} not allowed"
            )

    # Read and validate file size
    contents = await file.read()
    file_size_mb = len(contents) / (1024 * 1024)

    if file_size_mb > settings.MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {settings.MAX_FILE_SIZE_MB}MB"
        )

    # Reset file position for subsequent reads
    await file.seek(0)

    return file


# ============================================================================
# Storage Helpers
# ============================================================================

def get_upload_dir() -> str:
    """Get upload directory, creating it if necessary."""
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    return str(upload_dir)


def save_upload_file(
    file: UploadFile,
    verification_id: str,
    document_type: str
) -> tuple[str, str]:
    """
    Save uploaded file to storage.

    Args:
        file: UploadFile object
        verification_id: Verification ID for organizing uploads
        document_type: Type of document (ic_front, ic_back, passport)

    Returns:
        Tuple of (file_path, original_filename)
    """
    import shutil
    from pathlib import Path

    # Create verification-specific directory
    upload_dir = Path(settings.UPLOAD_DIR) / verification_id
    upload_dir.mkdir(parents=True, exist_ok=True)

    # Generate unique filename
    unique_filename = generate_unique_filename(file.filename)
    file_path = upload_dir / unique_filename

    # Save file
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    logger.info(f"Saved file to: {file_path}")

    return str(file_path), file.filename


def delete_upload_files(verification_id: str) -> bool:
    """
    Delete all uploaded files for a verification.

    Args:
        verification_id: Verification ID

    Returns:
        True if deleted, False otherwise
    """
    import shutil
    from pathlib import Path

    try:
        upload_dir = Path(settings.UPLOAD_DIR) / verification_id
        if upload_dir.exists():
            shutil.rmtree(upload_dir)
            logger.info(f"Deleted upload directory: {upload_dir}")
            return True
        return False
    except Exception as e:
        logger.error(f"Failed to delete upload files: {e}")
        return False
