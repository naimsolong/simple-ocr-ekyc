"""
Core Pydantic Models & Enums for E-KYC OCR System
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from enum import Enum
import uuid


class VerificationStatus(str, Enum):
    """Status of a verification request."""
    PENDING = "pending"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentType(str, Enum):
    """Type of document being verified."""
    IC_FRONT = "ic_front"
    IC_BACK = "ic_back"
    PASSPORT = "passport"


class OCREngine(str, Enum):
    """Available OCR engines."""
    TESSERACT = "tesseract"
    GOOGLE_VISION = "google_vision"


# ============================================================================
# Request/Response Models
# ============================================================================

class UploadResponse(BaseModel):
    verification_id: str
    status: Literal["uploaded"]
    message: str


class ProcessResponse(BaseModel):
    verification_id: str
    status: Literal["processing", "queued"]
    message: str


class NRICData(BaseModel):
    """Extracted data from Malaysian IC (NRIC)."""
    name: Optional[str] = None
    ic_number: Optional[str] = Field(default=None, pattern=r"^\d{6}-\d{2}-\d{4}$")
    address: Optional[str] = None
    photo_base64: Optional[str] = None
    nric_front_hash: Optional[str] = None
    nric_back_hash: Optional[str] = None


class PassportData(BaseModel):
    """Extracted data from Passport (MRZ)."""
    name: Optional[str] = None
    passport_number: Optional[str] = None
    nationality: Optional[str] = None
    date_of_birth: Optional[str] = None  # YYMMDD format
    expiry_date: Optional[str] = None     # YYMMDD format
    gender: Optional[Literal["M", "F", "X"]] = None
    photo_base64: Optional[str] = None
    mrz_code: Optional[str] = None


class VerificationResultData(BaseModel):
    """Complete verification result."""
    document_type: Literal["nric", "passport"]
    nric_data: Optional[NRICData] = None
    passport_data: Optional[PassportData] = None
    raw_ocr_text: Optional[str] = None
    ocr_confidence: float = Field(ge=0.0, le=1.0, default=0.0)
    processed_at: datetime


class ResultResponse(BaseModel):
    """API response for result endpoint."""
    verification_id: str
    status: Literal["pending", "processing", "completed", "failed"]
    data: Optional[VerificationResultData] = None
    error_message: Optional[str] = None
    liveness_score: Optional[float] = None
    liveness_passed: Optional[bool] = None


class LivenessResponse(BaseModel):
    """Liveness check response."""
    verification_id: str
    liveness_passed: bool
    confidence: float = Field(ge=0.0, le=1.0)
    match_score: float = Field(ge=0.0, le=1.0)


class HealthResponse(BaseModel):
    """Health check response."""
    status: Literal["healthy", "degraded", "unhealthy"]
    ocr_engine: Literal["tesseract", "google_vision"]
    version: str = "1.0.0"


# ============================================================================
# Helper Functions
# ============================================================================

def generate_verification_id() -> str:
    """Generate a unique verification ID."""
    return str(uuid.uuid4())
