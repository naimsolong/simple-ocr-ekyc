"""
Result Route - Get verification results
GET /api/v1/result/{verification_id}
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.repositories.verification import VerificationRepository
from app.core.models import (
    ResultResponse,
    VerificationStatus,
    VerificationResultData,
    NRICData,
    PassportData
)
from datetime import datetime

import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Result"])


@router.get("/result/{verification_id}", response_model=ResultResponse)
async def get_result(
    verification_id: str,
    db: Session = Depends(get_db)
):
    """
    Get verification result.

    Use this endpoint to poll for processing results after calling POST /process.

    Args:
        verification_id: ID returned from upload endpoint

    Returns:
        ResultResponse with extracted data and status
    """
    repo = VerificationRepository(db)

    # Get verification
    verification = repo.get_verification(verification_id)
    if not verification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Verification not found: {verification_id}"
        )

    # Get extracted data
    extracted_data = repo.get_extracted_data(verification_id)

    # Get liveness result
    liveness_result = repo.get_liveness_result(verification_id)

    # Build response
    response = ResultResponse(
        verification_id=verification_id,
        status=verification.status.value,
        error_message=None
    )

    # Add extracted data if available
    if extracted_data:
        result_data = VerificationResultData(
            document_type=extracted_data.data_type,
            ocr_confidence=extracted_data.ocr_confidence,
            processed_at=extracted_data.processed_at,
            raw_ocr_text=extracted_data.raw_ocr_text
        )

        if extracted_data.data_type == "nric":
            json_data = extracted_data.json_data
            result_data.nric_data = NRICData(
                name=json_data.get("name"),
                ic_number=json_data.get("ic_number"),
                address=json_data.get("address"),
                nric_front_hash=json_data.get("nric_front_hash"),
                nric_back_hash=json_data.get("nric_back_hash")
            )
        elif extracted_data.data_type == "passport":
            json_data = extracted_data.json_data
            result_data.passport_data = PassportData(
                name=json_data.get("name"),
                passport_number=json_data.get("passport_number"),
                nationality=json_data.get("nationality"),
                date_of_birth=json_data.get("date_of_birth"),
                expiry_date=json_data.get("expiry_date"),
                gender=json_data.get("gender"),
                mrz_code=json_data.get("mrz_code")
            )

        response.data = result_data

    # Add liveness results if available
    if liveness_result:
        response.liveness_score = liveness_result.match_score
        response.liveness_passed = bool(liveness_result.liveness_passed)

    # Add error message if failed
    if verification.status == VerificationStatus.FAILED:
        response.error_message = "Processing failed. Please try again."

    return response
