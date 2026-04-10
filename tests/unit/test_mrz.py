"""Unit tests for MRZ parsing."""
import pytest
from app.services.parsing.mrz import MRZParser, MRZParseError


class TestMRZParser:
    """Test cases for MRZ parser."""

    def setup_method(self):
        """Set up test fixtures."""
        self.parser = MRZParser()

    def test_parse_td3_passport_valid(self):
        """Test parsing valid TD3 (passport) MRZ."""
        mrz = (
            "P<ERPMULLER<<HANNAH<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<<\n"
            "WS123456<7ERPMULLERHANNAH0801019F2501019<<<<<<<<<<<<06"
        )
        result = self.parser.parse(mrz)

        assert result["document_type"] == "passport"
        assert result["country_code"] == "WS"
        assert result["surname"] == "ERPMULLER"
        assert result["given_names"] == "HANNAH"
        assert result["document_number"] == "123456"
        assert result["nationality"] == "WS"
        assert result["date_of_birth"] == "1980-01-01"
        assert result["sex"] == "F"
        assert result["expiry_date"] == "2025-01-01"

    def test_parse_td1_id_card(self):
        """Test parsing TD1 format (ID cards)."""
        mrz = (
            "ID1234567890ABC1234567890<<<<\n"
            "<<<<<<STRANGE<<<<<<BORING<<<<\n"
            "123456<7<<<<<<0801019F2501019"
        )
        result = self.parser.parse(mrz)

        assert result["document_type"] == "id_card"
        assert result["document_number"] == "1234567890"

    def test_parse_td2_secondary(self):
        """Test parsing TD2 format (secondary ID)."""
        mrz = (
            "CC<ERPMULLER<<HANNAH<<<<<<<<<<<\n"
            "WS123456<7<<<<<<<<<<<<<<0801019"
        )
        result = self.parser.parse(mrz)

        assert result["document_type"] == "td2"
        assert result["country_code"] == "CC"
        assert result["surname"] == "ERPMULLER"
        assert result["given_names"] == "HANNAH"

    def test_validate_checkdigit_passport(self):
        """Test check digit validation for passport."""
        # Valid check digit
        assert self.parser._validate_checkdigit("WS123456", "7") is True

        # Invalid check digit
        assert self.parser._validate_checkdigit("WS123456", "0") is False

    def test_calculate_checkdigit(self):
        """Test check digit calculation."""
        # Known values from ICAO 9303
        assert self.parser._calculate_checkdigit("WS1234567") == 7
        assert self.parser._calculate_checkdigit("ERPMULLER") == 9
        assert self.parser._calculate_checkdigit("HANNAH") == 8

    def test_date_parsing(self):
        """Test MRZ date parsing (YYMMDD to YYYY-MM-DD)."""
        assert self.parser._parse_date("800101") == "1980-01-01"
        assert self.parser._parse_date("000101") == "2000-01-01"
        assert self.parser._parse_date("990631") == "1999-06-31"

    def test_date_parsing_invalid(self):
        """Test that invalid dates raise error."""
        with pytest.raises(MRZParseError):
            self.parser._parse_date("991331")  # Invalid day 31 for June

    def test_clean_mrz(self):
        """Test MRZ cleaning (removing newlines and padding)."""
        dirty = "P<NAME<<<<<<<\nWS123456"
        clean = self.parser._clean_mrz(dirty)
        assert "\n" not in clean
        assert "<<" in clean

    def test_empty_mrz_raises_error(self):
        """Test that empty MRZ raises error."""
        with pytest.raises(MRZParseError):
            self.parser.parse("")

    def test_invalid_format_raises_error(self):
        """Test that invalid MRZ format raises error."""
        with pytest.raises(MRZParseError):
            self.parser.parse("NOTAVALIDMRZFORMAT1234567890")
