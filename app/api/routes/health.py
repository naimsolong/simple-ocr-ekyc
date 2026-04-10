"""
Health Route - Health check endpoint
GET /api/v1/health
"""
from fastapi import APIRouter

from app.core.models import HealthResponse
from app.services.ocr.engine import OCREngineSelector
from app.config import settings

import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.

    Returns:
        HealthResponse with service status
    """
    # Check current OCR engine
    ocr_engine = OCREngineSelector.get_current_engine_name()

    # Check if engine is available
    engine_available = OCREngineSelector.is_engine_available(ocr_engine)

    # Determine overall status
    if engine_available:
        status = "healthy"
    else:
        status = "degraded"

    return HealthResponse(
        status=status,
        ocr_engine=ocr_engine,
        version="1.0.0"
    )
