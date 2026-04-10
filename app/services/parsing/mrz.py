"""
MRZ Parser for Passport (Machine Readable Zone)
Extracts data from ICAO Doc 9303 compliant passports
"""
import re
import logging
from typing import Optional, Dict
from datetime import datetime

from app.core.exceptions import MRZParsingError

logger = logging.getLogger(__name__)


class MRZParser:
    """
    Parser for Passport Machine Readable Zone (MRZ).

    Supports:
    - TD1: 3 lines x 30 characters (ID cards)
    - TD2: 2 lines x 36 characters (some passports)
    - TD3: 2 lines x 44 characters (standard passports)

    Malaysian passports use TD3 format.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def parse(self, mrz_text: str) -> Dict:
        """
        Parse MRZ text and extract passport data.

        Args:
            mrz_text: Raw MRZ text (2 or 3 lines)

        Returns:
            Dict with extracted passport fields
        """
        result = {
            "name": None,
            "passport_number": None,
            "nationality": None,
            "date_of_birth": None,
            "expiry_date": None,
            "gender": None,
            "mrz_code": None,
            "is_valid": False,
            "document_type": None,
            "raw_data": mrz_text
        }

        try:
            # Clean and normalize MRZ text
            lines = self._clean_mrz(mrz_text)

            if len(lines) == 2:
                # TD3 format (passports)
                result["document_type"] = "TD3"
                parsed = self._parse_td3(lines)
                result.update(parsed)
            elif len(lines) == 3:
                # TD1 format (ID cards)
                result["document_type"] = "TD1"
                parsed = self._parse_td1(lines)
                result.update(parsed)
            else:
                self.logger.warning(f"Unexpected MRZ line count: {len(lines)}")
                return result

            result["mrz_code"] = "\n".join(lines)
            result["is_valid"] = self.validate(result)

            self.logger.info(f"Parsed MRZ: {result['document_type']}, valid: {result['is_valid']}")

        except Exception as e:
            self.logger.error(f"MRZ parsing failed: {e}")

        return result

    def _clean_mrz(self, mrz_text: str) -> list:
        """Clean and normalize MRZ text."""
        lines = []
        for line in mrz_text.split("\n"):
            # Remove extra whitespace
            line = line.strip()
            # Replace spaces with < for consistency
            line = line.replace(" ", "<")
            # Remove any non-MRZ characters
            line = re.sub(r'[^A-Z0-9<]', '', line.upper())
            if len(line) >= 30:  # Minimum MRZ line length
                lines.append(line)
        return lines

    def _parse_td3(self, lines: list) -> Dict:
        """
        Parse TD3 format (standard passport).
        Line 1: Names, country code, surname, given names
        Line 2: Passport number, nationality, DOB, gender, expiry, personal numbers
        """
        if len(lines) < 2:
            return {}

        line1 = lines[0]
        line2 = lines[1]

        result = {}

        # Line 1: P<COUNTRY<SURNAME<<GIVEN<NAMES<<<<
        # Format: P< + 2 country code + < + surname + << + given names + <<<
        if line1.startswith("P<"):
            # Extract country code
            country = line1[2:5].replace("<", "")

            # Extract names
            name_part = line1[5:]
            name_parts = name_part.split("<<")
            if len(name_parts) >= 2:
                surname = name_parts[0].replace("<", " ").strip()
                given_names = name_parts[1].replace("<", " ").strip()
                result["name"] = f"{surname}::{given_names}" if surname else given_names
                result["surname"] = surname
                result["given_names"] = given_names
            else:
                result["name"] = name_part.replace("<", " ").strip()

            result["nationality"] = country

        # Line 2: PPPPPPPPP<CCCCC<DOB<S<EXP<D<<< or similar
        # Format: PPPPPPPPP< + optional check + DOB + gender + expiry + optional data
        passport_number = ""
        dob = ""
        gender = ""
        expiry = ""

        if len(line2) >= 44:
            # Passport number (positions 0-8)
            passport_number = line2[0:9].replace("<", "")

            # DOB (positions 13-19)
            dob_raw = line2[13:19]
            if dob_raw.isdigit():
                dob = self._parse_date(dob_raw)

            # Gender (position 20)
            gender_char = line2[20] if len(line2) > 20 else ""
            gender_map = {"M": "Male", "F": "Female", "X": "Unknown"}
            gender = gender_map.get(gender_char, None)

            # Expiry (positions 21-27)
            expiry_raw = line2[21:27]
            if expiry_raw.isdigit():
                expiry = self._parse_date(expiry_raw)

        result["passport_number"] = passport_number
        result["date_of_birth"] = dob
        result["gender"] = gender
        result["expiry_date"] = expiry

        return result

    def _parse_td1(self, lines: list) -> Dict:
        """
        Parse TD1 format (ID cards).
        Line 1: Country code, surname, given names
        Line 2: Optional data, DOB, gender, expiry, etc.
        Line 3: More optional data
        """
        if len(lines) < 3:
            return {}

        line1 = lines[0]
        line2 = lines[1]
        line3 = lines[2]

        result = {}

        # Line 1: AA<BBBB<<CCCC<<D<<D<<D<<D<<<
        if len(line1) >= 30:
            # Extract country code
            country = line1[0:3].replace("<", "")
            result["nationality"] = country

            # Extract names
            name_part = line1[5:].split("<<")[0] if "<<" in line1 else line1[5:]
            result["name"] = name_part.replace("<", " ").strip()

        # Line 2: ID number, DOB, gender, expiry
        if len(line2) >= 30:
            # ID/Passport number (positions 0-9)
            result["passport_number"] = line2[0:10].replace("<", "")

            # DOB (positions 13-19)
            dob_raw = line2[13:19]
            if dob_raw.isdigit():
                result["date_of_birth"] = self._parse_date(dob_raw)

            # Gender (position 20)
            gender_char = line2[20] if len(line2) > 20 else ""
            gender_map = {"M": "Male", "F": "Female", "X": "Unknown"}
            result["gender"] = gender_map.get(gender_char, None)

            # Expiry (positions 21-27)
            expiry_raw = line2[21:27]
            if expiry_raw.isdigit():
                result["expiry_date"] = self._parse_date(expiry_raw)

        return result

    def _parse_date(self, date_str: str) -> Optional[str]:
        """
        Parse MRZ date format (YYMMDD) to ISO format (YYYY-MM-DD).

        Args:
            date_str: Date in YYMMDD format

        Returns:
            Date in YYYY-MM-DD format or None
        """
        try:
            if len(date_str) != 6 or not date_str.isdigit():
                return None

            yy = int(date_str[:2])
            mm = int(date_str[2:4])
            dd = int(date_str[4:6])

            # Determine century
            if yy >= 00 and yy <= 25:
                full_year = 2000 + yy
            else:
                full_year = 1900 + yy

            # Validate date components
            if mm < 1 or mm > 12 or dd < 1 or dd > 31:
                return None

            return f"{full_year}-{mm:02d}-{dd:02d}"

        except Exception:
            return None

    def validate(self, data: Dict) -> bool:
        """
        Validate parsed MRZ data.

        Args:
            data: Parsed MRZ data

        Returns:
            True if valid, False otherwise
        """
        try:
            # Check required fields
            if not data.get("passport_number"):
                return False

            if not data.get("name"):
                return False

            # Validate date formats
            if data.get("date_of_birth"):
                if not self._validate_iso_date(data["date_of_birth"]):
                    return False

            if data.get("expiry_date"):
                if not self._validate_iso_date(data["expiry_date"]):
                    return False

            # Validate passport number format (usually 8-9 chars for Malaysian)
            passport = data.get("passport_number", "")
            if not passport or len(passport) < 6:
                return False

            # Validate gender
            if data.get("gender") not in ["Male", "Female", "Unknown", None]:
                return False

            return True

        except Exception as e:
            self.logger.warning(f"MRZ validation error: {e}")
            return False

    def _validate_iso_date(self, date_str: str) -> bool:
        """Validate ISO date format (YYYY-MM-DD)."""
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            return True
        except Exception:
            return False

    def extract_from_text(self, full_text: str) -> str:
        """
        Extract MRZ lines from full OCR text.

        Args:
            full_text: Full OCR text

        Returns:
            Extracted MRZ text
        """
        lines = []

        # MRZ typically contains only these characters
        for line in full_text.split("\n"):
            # Clean and check if line looks like MRZ
            cleaned = re.sub(r'[^A-Z0-9<]', '', line.upper())

            # MRZ lines are usually 30, 36, or 44 chars and contain multiple <
            if len(cleaned) >= 28 and cleaned.count("<") >= 3:
                # This looks like an MRZ line
                lines.append(cleaned[:44])  # Take max 44 chars

        return "\n".join(lines[:2])  # Return first 2 MRZ-like lines
