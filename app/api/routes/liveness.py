"""
Liveness Route - Submit selfie for face comparison
POST /api/v1/liveness/{verification_id}
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.repositories.verification import VerificationRepository
from app.core.models import (
    LivenessResponse,
    VerificationStatus
)
from app.services.liveness.checker import LivenessChecker
from app.api.deps import validate_upload_file, save_upload_file
from app.core.exceptions import VerificationNotFoundError

import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Liveness"])


@router.post("/liveness/{verification_id}", response_model=LivenessResponse)
async def check_liveness(
    verification_id: str,
    selfie: UploadFile = Depends(validate_upload_file),
    db: Session = Depends(get_db)
):
    """
    Submit selfie for liveness check.

    Compares the selfie with the photo extracted from the uploaded
    document (IC or passport) to verify the person is real.

    Args:
        verification_id: ID returned from upload endpoint
        selfie: Selfie image file

    Returns:
        LivenessResponse with match score and pass/fail
    """
    repo = VerificationRepository(db)

    # Get verification
    verification = repo.get_verification(verification_id)
    if not verification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Verification not found: {verification_id}"
        )

    # Check if document processing is complete
    if verification.status != VerificationStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Document not yet processed. Current status: {verification.status.value}"
        )

    # Get extracted data to find the reference image
    extracted_data = repo.get_extracted_data(verification_id)
    if not extracted_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No extracted data found. Please process document first."
        )

    # Get document images to find reference photo
    images = repo.get_images(verification_id)
    if not images:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No document images found."
        )

    # For now, use IC front or passport as reference
    # In production, you'd extract the photo from the document
    reference_image = None
    for img in images:
        if img.image_type.value in ["ic_front", "passport"]:
            reference_image = img.file_path
            break

    if not reference_image:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No suitable reference image found."
        )

    try:
        # Save selfie
        selfie_path, _ = save_upload_file(
            selfie,
            verification_id,
            "selfie"
        )

        # Perform liveness check
        checker = LivenessChecker()
        result = checker.compare_faces(
            reference_image_path=reference_image,
            selfie_image_path=selfie_path
        )

        # Save result to database
        repo.save_liveness_result(
            verification_id=verification_id,
            selfie_path=selfie_path,
            match_score=result["match_score"],
            confidence=result["confidence"],
            liveness_passed=result["liveness_passed"]
        )

        logger.info(
            f"Liveness check completed: verification_id={verification_id}, "
            f"passed={result['liveness_passed']}, score={result['match_score']:.3f}"
        )

        return LivenessResponse(
            verification_id=verification_id,
            liveness_passed=result["liveness_passed"],
            confidence=result["confidence"],
            match_score=result["match_score"]
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Liveness check failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Liveness check failed: {str(e)}"
        )
