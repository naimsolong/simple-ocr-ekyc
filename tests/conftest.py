"""Pytest configuration and fixtures."""
import pytest
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@pytest.fixture
def sample_nric_text():
    """Sample OCR text from NRIC front."""
    return """
    KAD PENGENALAN
    NATIONAL IDENTIFICATION CARD

    NAME: AHMAD BIN ABU
    No. Kad: 900101-01-1234

    Address:
    No 123, Jalan 1
    Taman Baru
    50000 Kuala Lumpur
    """


@pytest.fixture
def sample_mrz_text():
    """Sample MRZ text from passport."""
    return (
        "P<MYSPAHMAD<<AHMAD<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<\n"
        "A1234567<5MYSPAHMD8001019M2501019<<<<<<<<<<<<<<02"
    )


@pytest.fixture
def sample_image_path(tmp_path):
    """Create a temporary image file path."""
    image_file = tmp_path / "test_image.jpg"
    image_file.write_bytes(b"fake image data")
    return str(image_file)
