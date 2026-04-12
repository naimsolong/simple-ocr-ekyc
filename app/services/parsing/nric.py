"""
NRIC Parser & Validator for Malaysian IC
Extracts and validates data from Malaysian Identity Card (NRIC)
"""
import re
import logging
from typing import Optional, Dict, Tuple
from datetime import datetime

from app.core.exceptions import NRICValidationError

logger = logging.getLogger(__name__)


class NRICParser:
    """
    Parser and validator for Malaysian IC (NRIC) numbers.

    Malaysian IC Format: YYMMDD-SS-NNNN
    - YYMMDD: Date of birth
    - SS: Gender and birthplace code (odd = male, even = female)
    - NNNN: Sequence number
    - Last digit: Checksum (modified Malaysian algorithm)
    """

    # State codes for birthplace
    STATE_CODES = {
        "01": "Johor", "02": "Kedah", "03": "Kelantan", "04": "Melaka",
        "05": "Negeri Sembilan", "06": "Pahang", "07": "Pulau Pinang",
        "08": "Perak", "09": "Perlis", "10": "Selangor",
        "11": "Terengganu", "12": "Sabah", "13": "Sarawak",
        "14": "Kuala Lumpur", "15": "Labuan", "16": "Putrajaya",
        "21": "Singapore", "22": "Brunei", "23": "Indonesia",
        "24": "Philippines", "25": "Thailand", "26": "Vietnam",
        "27": "Myanmar", "28": "Cambodia", "29": "Laos",
        "30": "India", "31": "Pakistan", "32": "Bangladesh",
        "33": "Sri Lanka", "34": "Afghanistan", "35": "Iran",
        "36": "Iraq", "37": "Jordan", "38": "Lebanon", "39": "Syria",
        "40": "Palestine", "41": "Saudi Arabia", "42": "Yemen",
        "43": "Egypt", "44": "Libya", "45": "Sudan", "46": "Algeria",
        "47": "Tunisia", "48": "Morocco", "49": "Turkey", "50": "Other",
    }

    # Weights for checksum calculation (modified Malaysian IC algorithm)
    DIGIT_WEIGHTS = [2, 3, 4, 5, 6, 7, 8, 9, 2, 3, 4, 5]

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def parse(self, raw_text: str) -> Dict:
        """
        Parse NRIC data from raw OCR text.

        Args:
            raw_text: Raw text from OCR

        Returns:
            Dict with extracted NRIC fields
        """
        result = {
            "name": None,
            "ic_number": None,
            "address": None,
            "date_of_birth": None,
            "gender": None,
            "state": None,
            "is_valid": False,
            "raw_number": None
        }

        try:
            # Extract IC number
            ic_number = self._extract_ic_number(raw_text)
            if ic_number:
                result["raw_number"] = ic_number
                result["ic_number"] = ic_number

                # Always extract structural fields from the IC number —
            # they come from the number format, not the checksum.
            # is_valid reflects checksum integrity separately.
                result["date_of_birth"] = self._extract_birth_date(ic_number)
                result["gender"] = self._extract_gender(ic_number)
                result["state"] = self._extract_state(ic_number)
                result["is_valid"] = self.validate(ic_number)

            # Extract name (usually after "NAMA" or "NAME")
            result["name"] = self._extract_name(raw_text)

            # Extract address (usually after "ALAMAT" or "ADDRESS")
            result["address"] = self._extract_address(raw_text)

            self.logger.info(f"Parsed NRIC: {result['ic_number']}, valid: {result['is_valid']}")

        except Exception as e:
            self.logger.error(f"NRIC parsing failed: {e}")

        return result

    def _extract_ic_number(self, text: str) -> Optional[str]:
        """Extract IC number from raw text using regex."""
        # Pattern for IC number: 12 digits with optional hyphen
        patterns = [
            r'\b(\d{6}-\d{2}-\d{4})\b',  # With hyphens: YYMMDD-SS-NNNN
            r'\b(\d{12})\b',              # Without hyphens
        ]

        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                ic_raw = match.group(1).replace("-", "")
                return f"{ic_raw[:6]}-{ic_raw[6:8]}-{ic_raw[8:]}"

        return None

    def validate(self, ic_number: str) -> bool:
        """
        Validate Malaysian IC number using checksum algorithm.

        Args:
            ic_number: IC number in format YYMMDD-SS-NNNN

        Returns:
            True if valid, False otherwise
        """
        try:
            # Remove hyphens
            ic_clean = ic_number.replace("-", "")

            if len(ic_clean) != 12:
                return False

            if not ic_clean.isdigit():
                return False

            # Validate birth date
            birth_date = ic_clean[:6]
            if not self._validate_date(birth_date):
                return False

            # Validate checksum
            if not self._validate_checksum(ic_clean):
                return False

            return True

        except Exception as e:
            self.logger.warning(f"IC validation error: {e}")
            return False

    def _validate_date(self, date_str: str) -> bool:
        """Validate YYMMDD date portion."""
        try:
            # Handle 2-digit year
            year = int(date_str[:2])
            month = int(date_str[2:4])
            day = int(date_str[4:6])

            # Handle century (assuming 1900s or 2000s based on year)
            current_year = datetime.now().year
            if year >= 00 and year <= 25:  # 2000-2025
                full_year = 2000 + year
            else:
                full_year = 1900 + year

            if month < 1 or month > 12:
                return False

            # Check day is valid for month
            if day < 1 or day > 31:
                return False

            # Basic sanity check - birth year shouldn't be in future
            if full_year > current_year:
                return False

            return True

        except Exception:
            return False

    def _validate_checksum(self, ic_clean: str) -> bool:
        """
        Validate checksum using modified weight algorithm.
        Malaysian IC uses a specific checksum calculation.
        """
        try:
            digits = [int(d) for d in ic_clean]

            # Apply weights
            total = 0
            for i in range(12):
                total += digits[i] * self.DIGIT_WEIGHTS[i]

            # Calculate checksum digit
            remainder = total % 11
            checksum = 11 - remainder
            if checksum == 10:
                checksum = 0
            elif checksum == 11:
                checksum = 0

            # Compare with last digit
            return digits[11] == checksum

        except Exception as e:
            self.logger.warning(f"Checksum validation error: {e}")
            return False

    def _extract_birth_date(self, ic_number: str) -> Optional[str]:
        """Extract date of birth from IC number."""
        try:
            ic_clean = ic_number.replace("-", "")
            yy = int(ic_clean[:2])
            mm = ic_clean[2:4]
            dd = ic_clean[4:6]

            # Determine full year
            current_year = datetime.now().year
            if yy >= 00 and yy <= 25:
                full_year = 2000 + yy
            else:
                full_year = 1900 + yy

            return f"{full_year}-{mm}-{dd}"

        except Exception:
            return None

    def _extract_gender(self, ic_number: str) -> Optional[str]:
        """Extract gender from IC number (SS code)."""
        try:
            ic_clean = ic_number.replace("-", "")
            state_gender_code = int(ic_clean[6:8])

            # Odd = Male, Even = Female
            return "Male" if state_gender_code % 2 == 1 else "Female"

        except Exception:
            return None

    def _extract_state(self, ic_number: str) -> Optional[str]:
        """Extract birthplace state from IC number."""
        try:
            ic_clean = ic_number.replace("-", "")
            state_code = ic_clean[6:8]

            return self.STATE_CODES.get(state_code, f"Unknown ({state_code})")

        except Exception:
            return None

    # Words that appear on the IC card as labels or section headers —
    # never a person's name.
    _LABEL_WORDS = {
        "NAMA", "NAME", "ALAMAT", "ADDRESS", "WARGANEGARA", "NATIONALITY",
        "JANTINA", "GENDER", "TARIKH", "DATE", "LAHIR", "BIRTH",
        "KAD", "PENGENALAN", "MALAYSIA", "MYKAD", "MYTENTERA",
        "POLIS", "PDRM", "TINGKAT", "FLOOR", "LOT", "BLOK",
    }

    def _extract_name(self, text: str) -> Optional[str]:
        """Extract name from OCR text."""
        try:
            # Priority 1: explicit NAMA / NAME label on the same or next line
            label_match = re.search(
                r'(?:NAMA|NAME)[:\s]+([A-Z][A-Z\s/\'@.-]{2,60}?)(?:\n|$)',
                text, re.IGNORECASE
            )
            if label_match:
                name = re.sub(r'\s+', ' ', label_match.group(1)).strip()
                if len(name) >= 3:
                    return name.upper()

            # Priority 2: scan all-caps lines that appear after the IC number.
            # The IC number acts as a reliable anchor — the name is always below it.
            ic_match = re.search(r'\d{6}-\d{2}-\d{4}', text)
            search_text = text[ic_match.end():] if ic_match else text

            # Words that indicate an address line, not a name line.
            _ADDRESS_PREFIXES = {
                "GDW", "NO", "LOT", "BLOK", "BLOCK", "TINGKAT",
                "JALAN", "JLN", "LORONG", "LRG", "TAMAN", "TMN",
                "KAMPUNG", "KG", "DESA", "BANDAR", "PANDAN",
                "FLAT", "APARTMENT", "APT", "SUITE", "LEVEL",
            }

            name_parts = []
            for line in search_text.split("\n"):
                line = line.strip()
                if not line:
                    continue
                # Must be all-caps alpha (spaces/apostrophes/slashes allowed)
                if not re.fullmatch(r"[A-Z][A-Z '\/@.-]{0,59}", line):
                    continue
                words = line.split()
                if len(words) < 1 or len(words) > 6:
                    continue
                if any(w in self._LABEL_WORDS for w in words):
                    continue
                # Stop collecting if the line starts with an address prefix
                if words[0] in _ADDRESS_PREFIXES:
                    break
                # Stop collecting once we hit a postal code or digit sequence
                if re.search(r'\d{4,}', line):
                    break
                name_parts.append(line)
                # A Malaysian name spans at most 2 consecutive lines
                if len(name_parts) == 2:
                    break

            if name_parts:
                name = re.sub(r'\s+', ' ', " ".join(name_parts)).strip()
                if len(name) >= 3:
                    return name.upper()

            return None

        except Exception:
            return None

    # Malaysian state names used to anchor unlabeled address blocks.
    _STATE_NAMES = {
        "JOHOR", "KEDAH", "KELANTAN", "MELAKA", "NEGERI SEMBILAN",
        "PAHANG", "PULAU PINANG", "PERAK", "PERLIS", "SELANGOR",
        "TERENGGANU", "SABAH", "SARAWAK", "KUALA LUMPUR", "LABUAN",
        "PUTRAJAYA",
    }

    def _extract_address(self, text: str) -> Optional[str]:
        """Extract address from OCR text."""
        try:
            # Priority 1: explicit ALAMAT / ADDRESS label
            label_match = re.search(
                r'(?:ALAMAT|ADDRESS)[:\s]*(.+?)(?:\n\n|\Z)',
                text, re.DOTALL | re.IGNORECASE
            )
            if label_match:
                address = re.sub(r'\s+', ' ', label_match.group(1)).strip()
                if len(address) >= 10:
                    return address

            # Priority 2: explicit structural keywords (LOT, BLOK, TINGKAT …)
            kw_match = re.search(
                r'(?:TINGKAT|FLOOR|LOT|BLOK|BUILDING|NO\.?|JALAN|JLN|TAMAN|TMN)'
                r'[^,\n]+(?:\n[^\n]+){0,4}',
                text, re.IGNORECASE
            )
            if kw_match:
                address = re.sub(r'\s+', ' ', kw_match.group(0)).strip()
                if len(address) >= 10:
                    return address

            # Priority 3 (fallback): anchor on the IC number, skip the name
            # block immediately below it, then collect all remaining non-blank
            # lines until a section label (WARGANEGARA, etc.) or end of text.
            # Blank lines are skipped — Tesseract inserts them between blocks.
            lines = text.split("\n")
            non_blank = [(i, l.strip()) for i, l in enumerate(lines) if l.strip()]

            # Find IC number line index
            ic_line_idx = next(
                (i for i, l in non_blank if re.search(r'\d{6}-\d{2}-\d{4}', l)),
                None
            )
            if ic_line_idx is not None:
                after_ic = [(i, l) for i, l in non_blank if i > ic_line_idx]

                # Skip name lines: consume up to 2 consecutive all-caps lines
                # that do NOT start with an address prefix.
                _ADDRESS_PREFIXES_SET = {
                    "GDW", "NO", "LOT", "BLOK", "BLOCK", "TINGKAT",
                    "JALAN", "JLN", "LORONG", "LRG", "TAMAN", "TMN",
                    "KAMPUNG", "KG", "DESA", "BANDAR", "FLAT",
                    "APARTMENT", "APT",
                }
                name_lines_skipped = 0
                addr_start_pos = 0
                for pos, (_, l) in enumerate(after_ic):
                    words = l.split()
                    is_label   = any(w in self._LABEL_WORDS for w in words)
                    is_addr_kw = words[0] in _ADDRESS_PREFIXES_SET if words else False
                    has_digit  = bool(re.search(r'\d', l))
                    is_all_caps = bool(re.fullmatch(r"[A-Z][A-Z '\/@.-]{0,59}", l))

                    if is_all_caps and not is_label and not is_addr_kw and not has_digit:
                        name_lines_skipped += 1
                        if name_lines_skipped >= 2:
                            addr_start_pos = pos + 1
                            break
                    else:
                        # First non-name line — address starts here
                        addr_start_pos = pos
                        break

                # Collect address lines from addr_start_pos onwards
                addr_lines = []
                for _, l in after_ic[addr_start_pos:]:
                    if any(w in l.upper().split() for w in self._LABEL_WORDS):
                        break
                    addr_lines.append(l)

                if addr_lines:
                    address = ", ".join(addr_lines)
                    address = re.sub(r'\s+', ' ', address).strip()
                    if len(address) >= 10:
                        return address

            return None

        except Exception:
            return None

    def format_ic_display(self, ic_number: str) -> str:
        """Format IC number for display."""
        ic_clean = ic_number.replace("-", "")
        return f"{ic_clean[:6]}-{ic_clean[6:8]}-{ic_clean[8:]}"
