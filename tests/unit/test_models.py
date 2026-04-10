"""Unit tests for Pydantic models."""
import pytest
from pydantic import ValidationError
from app.core.models import (
    DocumentType,
    VerificationStatus,
    OCREngine,
    NRICData,
    PassportData,
    UploadResponse,
    ProcessResponse,
    ResultResponse,
    LivenessResponse,
    HealthResponse,
    generate_verification_id,
)


class TestDocumentType:
    """Test DocumentType enum."""

    def test_document_types(self):
        """Test all document types exist."""
        assert DocumentType.IC_FRONT.value == "ic_front"
        assert DocumentType.IC_BACK.value == "ic_back"
        assert DocumentType.PASSPORT.value == "passport"


class TestVerificationStatus:
    """Test VerificationStatus enum."""

    def test_statuses(self):
        """Test all statuses exist."""
        assert VerificationStatus.PENDING.value == "PENDING"
        assert VerificationStatus.UPLOADED.value == "UPLOADED"
        assert VerificationStatus.PROCESSING.value == "PROCESSING"
        assert VerificationStatus.COMPLETED.value == "COMPLETED"
        assert VerificationStatus.FAILED.value == "FAILED"


class TestOCREngine:
    """Test OCREngine enum."""

    def test_engines(self):
        """Test all OCR engines exist."""
        assert OCREngine.TESSERACT.value == "tesseract"
        assert OCREngine.GOOGLE_VISION.value == "google_vision"


class TestNRICData:
    """Test NRICData model."""

    def test_valid_nric(self):
        """Test valid NRIC data creation."""
        nric = NRICData(
            name="AHMAD BIN ABU",
            ic_number="900101-01-1234",
            address="No 123, Jalan 1, Taman Baru, 50000 Kuala Lumpur"
        )
        assert nric.name == "AHMAD BIN ABU"
        assert nric.ic_number == "900101-01-1234"

    def test_ic_number_validation(self):
        """Test IC number pattern validation."""
        # Valid format (12 digits with dashes)
        valid = NRICData(
            name="Test",
            ic_number="900101-01-1234"
        )
        assert valid.ic_number == "900101-01-1234"

        # Invalid format should fail
        with pytest.raises(ValidationError):
            NRICData(
                name="Test",
                ic_number="900101011234"  # Missing dashes
            )

    def test_nric_optional_fields(self):
        """Test NRIC optional fields."""
        nric = NRICData(name="Test", ic_number="900101-01-1234")
        assert nric.address is None
        assert nric.photo_base64 is None


class TestPassportData:
    """Test PassportData model."""

    def test_valid_passport(self):
        """Test valid passport data creation."""
        passport = PassportData(
            name="AHMAD BIN ABU",
            passport_number="A1234567",
            nationality="MYS",
            date_of_birth="1990-01-01",
            expiry_date="2030-01-01",
            gender="M"
        )
        assert passport.name == "AHMAD BIN ABU"
        assert passport.passport_number == "A1234567"
        assert passport.nationality == "MYS"

    def test_passport_optional_mrz(self):
        """Test MRZ code is optional."""
        passport = PassportData(
            name="Test",
            passport_number="A1234567",
            nationality="MYS",
            date_of_birth="1990-01-01",
            expiry_date="2030-01-01"
        )
        assert passport.mrz_code is None


class TestUploadResponse:
    """Test UploadResponse model."""

    def test_upload_response(self):
        """Test upload response creation."""
        response = UploadResponse(
            verification_id="abc123",
            status="uploaded",
            message="Document uploaded successfully"
        )
        assert response.verification_id == "abc123"
        assert response.status == "uploaded"


class TestProcessResponse:
    """Test ProcessResponse model."""

    def test_process_response(self):
        """Test process response creation."""
        response = ProcessResponse(
            verification_id="abc123",
            status="processing",
            message="Processing started"
        )
        assert response.verification_id == "abc123"
        assert response.status == "processing"


class TestLivenessResponse:
    """Test LivenessResponse model."""

    def test_liveness_response(self):
        """Test liveness response creation."""
        response = LivenessResponse(
            verification_id="abc123",
            liveness_passed=True,
            confidence=0.95,
            match_score=0.85
        )
        assert response.liveness_passed is True
        assert response.confidence == 0.95


class TestHealthResponse:
    """Test HealthResponse model."""

    def test_health_response(self):
        """Test health response creation."""
        response = HealthResponse(
            status="healthy",
            ocr_engine="tesseract",
            version="1.0.0"
        )
        assert response.status == "healthy"
        assert response.ocr_engine == "tesseract"


class TestGenerateVerificationId:
    """Test verification ID generation."""

    def test_generates_unique_ids(self):
        """Test that generated IDs are unique."""
        ids = [generate_verification_id() for _ in range(100)]
        assert len(set(ids)) == 100

    def test_id_format(self):
        """Test ID format (prefix + timestamp + random)."""
        import re
        pattern = r"^VER\d{16}[A-Z0-9]{8}$"
        for _ in range(10):
            id = generate_verification_id()
            assert re.match(pattern, id), f"ID {id} doesn't match pattern"
