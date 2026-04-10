"""
Data Extractor - Orchestrates OCR and Parsing
Main entry point for extracting data from documents
"""
import logging
from typing import Optional, Dict, Tuple
from pathlib import Path

from app.services.ocr.engine import get_ocr_engine
from app.services.parsing.nric import NRICParser
from app.services.parsing.mrz import MRZParser
from app.core.models import DocumentType, VerificationStatus
from app.core.exceptions import ParsingError
from app.db.repositories.verification import VerificationRepository

logger = logging.getLogger(__name__)


class DataExtractor:
    """
    Orchestrates the data extraction process:
    1. OCR text extraction
    2. Document-specific parsing (NRIC or Passport)
    3. Data validation
    4. Result formatting
    """

    def __init__(self, db_session=None):
        """
        Initialize data extractor.

        Args:
            db_session: Optional database session for repository access
        """
        self.db_session = db_session
        self.nric_parser = NRICParser()
        self.mrz_parser = MRZParser()
        self.ocr_engine = get_ocr_engine()

    def extract_from_ic_front(
        self,
        image_path: str,
        preprocess: bool = True
    ) -> Dict:
        """
        Extract data from IC front image.

        Args:
            image_path: Path to IC front image
            preprocess: Whether to preprocess image

        Returns:
            Dict with extracted IC front data
        """
        try:
            # Extract text using OCR
            raw_text, confidence = self._extract_text(image_path, preprocess)

            # Parse NRIC data
            nric_data = self.nric_parser.parse(raw_text)

            # Combine results
            result = {
                "document_type": "nric",
                "nric_data": nric_data,
                "raw_ocr_text": raw_text,
                "ocr_confidence": confidence,
                "source_image": str(image_path)
            }

            logger.info(f"Extracted IC front data: {nric_data.get('ic_number', 'N/A')}")
            return result

        except Exception as e:
            logger.error(f"IC front extraction failed: {e}")
            raise ParsingError(f"IC front extraction failed: {e}")

    def extract_from_ic_back(
        self,
        image_path: str,
        preprocess: bool = True
    ) -> Dict:
        """
        Extract data from IC back image.

        Args:
            image_path: Path to IC back image
            preprocess: Whether to preprocess image

        Returns:
            Dict with extracted IC back data (mainly address)
        """
        try:
            raw_text, confidence = self._extract_text(image_path, preprocess)

            # IC back mainly contains address
            nric_data = self.nric_parser.parse(raw_text)

            result = {
                "document_type": "nric_back",
                "nric_data": nric_data,
                "raw_ocr_text": raw_text,
                "ocr_confidence": confidence
            }

            logger.info(f"Extracted IC back data")
            return result

        except Exception as e:
            logger.error(f"IC back extraction failed: {e}")
            raise ParsingError(f"IC back extraction failed: {e}")

    def extract_from_passport(
        self,
        image_path: str,
        preprocess: bool = True
    ) -> Dict:
        """
        Extract data from passport image.

        Args:
            image_path: Path to passport image
            preprocess: Whether to preprocess image

        Returns:
            Dict with extracted passport data
        """
        try:
            raw_text, confidence = self._extract_text(image_path, preprocess)

            # First try MRZ parsing
            mrz_text = self.mrz_parser.extract_from_text(raw_text)

            if mrz_text:
                passport_data = self.mrz_parser.parse(mrz_text)
            else:
                # Fallback to general parsing
                passport_data = self.mrz_parser.parse(raw_text)

            result = {
                "document_type": "passport",
                "passport_data": passport_data,
                "raw_ocr_text": raw_text,
                "ocr_confidence": confidence
            }

            logger.info(f"Extracted passport data: {passport_data.get('passport_number', 'N/A')}")
            return result

        except Exception as e:
            logger.error(f"Passport extraction failed: {e}")
            raise ParsingError(f"Passport extraction failed: {e}")

    def _extract_text(
        self,
        image_path: str,
        preprocess: bool = True
    ) -> Tuple[str, float]:
        """
        Internal method to extract text using OCR engine.

        Args:
            image_path: Path to image
            preprocess: Whether to preprocess

        Returns:
            Tuple of (extracted_text, confidence_score)
        """
        text, regions = self.ocr_engine.extract_text_and_regions(
            image_path,
            preprocess=preprocess
        )

        # Calculate average confidence from regions
        confidences = [r["confidence"] for r in regions if r["confidence"] > 0]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        return text, avg_confidence

    def merge_ic_data(
        self,
        front_data: Dict,
        back_data: Dict
    ) -> Dict:
        """
        Merge IC front and back data.

        Args:
            front_data: Extracted IC front data
            back_data: Extracted IC back data

        Returns:
            Merged IC data
        """
        merged = {
            "document_type": "nric",
            "name": front_data.get("nric_data", {}).get("name"),
            "ic_number": front_data.get("nric_data", {}).get("ic_number"),
            "date_of_birth": front_data.get("nric_data", {}).get("date_of_birth"),
            "gender": front_data.get("nric_data", {}).get("gender"),
            "state": front_data.get("nric_data", {}).get("state"),
            "address": back_data.get("nric_data", {}).get("address"),
            "raw_ocr_text_front": front_data.get("raw_ocr_text"),
            "raw_ocr_text_back": back_data.get("raw_ocr_text"),
            "ocr_confidence": (
                front_data.get("ocr_confidence", 0.0) +
                back_data.get("ocr_confidence", 0.0)
            ) / 2
        }

        return merged


def extract_document_data(
    document_type: DocumentType,
    image_path: str,
    db_session=None
) -> Dict:
    """
    Convenience function to extract data based on document type.

    Args:
        document_type: Type of document
        image_path: Path to document image
        db_session: Optional database session

    Returns:
        Extracted data dictionary
    """
    extractor = DataExtractor(db_session)

    if document_type == DocumentType.IC_FRONT:
        return extractor.extract_from_ic_front(image_path)
    elif document_type == DocumentType.IC_BACK:
        return extractor.extract_from_ic_back(image_path)
    elif document_type == DocumentType.PASSPORT:
        return extractor.extract_from_passport(image_path)
    else:
        raise ValueError(f"Unsupported document type: {document_type}")
