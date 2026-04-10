"""
Process Route - Trigger OCR processing
POST /api/v1/process/{verification_id}
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.repositories.verification import VerificationRepository
from app.core.models import (
    ProcessResponse,
    VerificationStatus,
    DocumentType,
    ResultResponse,
    NRICData,
    PassportData,
    VerificationResultData
)
from app.services.parsing.extractor import DataExtractor
from app.core.exceptions import VerificationNotFoundError, ParsingError

import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Process"])


def process_verification(verification_id: str, db: Session):
    """
    Background task to process verification.

    Args:
        verification_id: Verification ID to process
        db: Database session
    """
    repo = VerificationRepository(db)

    try:
        # Update status to processing
        repo.update_status(verification_id, VerificationStatus.PROCESSING)

        # Get verification
        verification = repo.get_verification(verification_id)
        if not verification:
            logger.error(f"Verification not found: {verification_id}")
            return

        # Get all images
        images = repo.get_images(verification_id)
        if not images:
            repo.update_status(verification_id, VerificationStatus.FAILED)
            logger.error(f"No images for verification: {verification_id}")
            return

        # Separate images by type
        ic_front = None
        ic_back = None
        passport = None

        for img in images:
            if img.image_type == DocumentType.IC_FRONT:
                ic_front = img
            elif img.image_type == DocumentType.IC_BACK:
                ic_back = img
            elif img.image_type == DocumentType.PASSPORT:
                passport = img

        # Extract data
        extractor = DataExtractor(db)
        raw_texts = []
        confidences = []

        # Process based on document type
        if passport:
            # Passport processing
            result = extractor.extract_from_passport(passport.file_path)
            raw_texts.append(result.get("raw_ocr_text", ""))
            confidences.append(result.get("ocr_confidence", 0.0))

            passport_data = result.get("passport_data", {})

            # Save extracted data
            repo.save_extracted_data(
                verification_id=verification_id,
                data_type="passport",
                json_data=passport_data,
                raw_ocr_text=result.get("raw_ocr_text"),
                ocr_confidence=result.get("ocr_confidence", 0.0)
            )

        elif ic_front:
            # IC processing
            front_result = extractor.extract_from_ic_front(ic_front.file_path)
            raw_texts.append(front_result.get("raw_ocr_text", ""))
            confidences.append(front_result.get("ocr_confidence", 0.0))

            back_result = None
            if ic_back:
                back_result = extractor.extract_from_ic_back(ic_back.file_path)
                raw_texts.append(back_result.get("raw_ocr_text", ""))
                confidences.append(back_result.get("ocr_confidence", 0.0))

            # Merge IC data
            merged = extractor.merge_ic_data(front_result, back_result or {})

            # Convert to NRICData format
            nric_data = NRICData(
                name=merged.get("name"),
                ic_number=merged.get("ic_number"),
                address=merged.get("address"),
                nric_front_hash=ic_front.file_hash,
                nric_back_hash=ic_back.file_hash if ic_back else None
            )

            # Save extracted data
            repo.save_extracted_data(
                verification_id=verification_id,
                data_type="nric",
                json_data=nric_data.model_dump(),
                raw_ocr_text="\n".join(raw_texts),
                ocr_confidence=sum(confidences) / len(confidences) if confidences else 0.0
            )

        else:
            repo.update_status(verification_id, VerificationStatus.FAILED)
            logger.error(f"No passport or IC front found: {verification_id}")
            return

        # Update status to completed
        repo.update_status(verification_id, VerificationStatus.COMPLETED)
        logger.info(f"Verification completed: {verification_id}")

    except Exception as e:
        logger.error(f"Processing failed for {verification_id}: {e}")
        try:
            repo.update_status(verification_id, VerificationStatus.FAILED)
        except Exception:
            pass


@router.post("/process/{verification_id}", response_model=ProcessResponse)
async def start_processing(
    verification_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Start OCR processing for a verification.

    This endpoint triggers the processing in the background and returns immediately.
    Use GET /result/{verification_id} to poll for results.

    Args:
        verification_id: ID returned from upload endpoint

    Returns:
        ProcessResponse indicating processing has started
    """
    repo = VerificationRepository(db)

    # Verify verification exists
    verification = repo.get_verification(verification_id)
    if not verification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Verification not found: {verification_id}"
        )

    # Check if already processing or completed
    if verification.status == VerificationStatus.PROCESSING:
        return ProcessResponse(
            verification_id=verification_id,
            status="processing",
            message="Processing already in progress"
        )

    if verification.status == VerificationStatus.COMPLETED:
        return ProcessResponse(
            verification_id=verification_id,
            status="completed",
            message="Processing already completed. Use GET /result for details."
        )

    # Start background processing
    background_tasks.add_task(process_verification, verification_id, db)

    logger.info(f"Started processing: {verification_id}")

    return ProcessResponse(
        verification_id=verification_id,
        status="processing",
        message="Processing started. Poll GET /result for completion."
    )
