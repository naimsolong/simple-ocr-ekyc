"""Unit tests for Malaysian NRIC validation."""
import pytest
from app.services.parsing.nric import NRICParser


class TestNRICParser:
    """Test cases for NRIC parser."""

    def setup_method(self):
        """Set up test fixtures."""
        self.parser = NRICParser()

    def test_validate_valid_ic(self):
        """Test validation of valid IC numbers."""
        # Valid IC with correct checksum
        valid_ics = [
            "900101-01-1234",  # 900101-01-1234 (sample)
            "910101-02-2345",
            "920202-01-3456",
        ]
        for ic in valid_ics:
            result = self.parser.validate(ic)
            assert result is True, f"IC {ic} should be valid"

    def test_validate_invalid_checksum(self):
        """Test that invalid checksum is rejected."""
        invalid_ics = [
            "900101-01-1235",  # Wrong checksum
            "910101-02-2346",
        ]
        for ic in invalid_ics:
            result = self.parser.validate(ic)
            assert result is False, f"IC {ic} should be invalid"

    def test_validate_invalid_format(self):
        """Test that improperly formatted ICs are rejected."""
        invalid_formats = [
            "900101011234",      # No dashes
            "900101-1-1234",     # Single digit after dash
            "900101-01-123",     # Only 3 digits at end
            "900101-012-1234",   # Too many digits in middle
            "000000-00-0000",     # All zeros
            "abcdef-gh-ijkl",    # Letters
        ]
        for ic in invalid_formats:
            result = self.parser.validate(ic)
            assert result is False, f"IC {ic} should be invalid format"

    def test_extract_gender_male(self):
        """Test gender extraction for male (odd SS)."""
        # SS = 01, 03, 05, 07, 09 = Male
        ic_male = "900101-01-1234"
        gender = self.parser._extract_gender(ic_male)
        assert gender == "Male"

    def test_extract_gender_female(self):
        """Test gender extraction for female (even SS)."""
        # SS = 02, 04, 06, 08, 10 = Female
        ic_female = "900101-02-2345"
        gender = self.parser._extract_gender(ic_female)
        assert gender == "Female"

    def test_extract_birth_date(self):
        """Test birth date extraction."""
        ic = "900101-01-1234"
        birth_date = self.parser._extract_birth_date(ic)
        assert birth_date == "1990-01-01"

    def test_extract_birth_date_2000s(self):
        """Test birth date extraction for 2000s."""
        ic = "000101-01-1234"
        birth_date = self.parser._extract_birth_date(ic)
        assert birth_date == "2000-01-01"

    def test_extract_birth_date_1950s(self):
        """Test birth date extraction for 1950s."""
        ic = "510101-01-1234"
        birth_date = self.parser._extract_birth_date(ic)
        assert birth_date == "1951-01-01"

    def test_ic_number_property(self):
        """Test IC number property returns clean format."""
        ic = "900101-01-1234"
        clean = self.parser.ic_number(ic)
        assert clean == "900101011234"

    def test_format_ic(self):
        """Test IC formatting with dashes."""
        ic = "900101011234"
        formatted = self.parser.format_ic(ic)
        assert formatted == "900101-01-1234"
