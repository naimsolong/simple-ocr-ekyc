"""
Google Cloud Vision OCR Engine Implementation
Cloud-based OCR using Google Vision API
"""
from google.cloud import vision
from google.cloud.vision_v1 import types
import io
from typing import Tuple, List, Dict
import logging

from app.services.ocr.base import BaseOCREngine
from app.core.exceptions import OCREngineError

logger = logging.getLogger(__name__)


class GoogleVisionOCREngine(BaseOCREngine):
    """
    Google Cloud Vision API OCR engine implementation.

    Requires:
    - Google Cloud Vision API enabled
    - Service account credentials JSON file
    - GOOGLE_APPLICATION_CREDENTIALS env var or credentials_path
    """

    def __init__(
        self,
        credentials_path: str = None,
        api_key: str = None
    ):
        """
        Initialize Google Vision OCR engine.

        Args:
            credentials_path: Path to service account JSON credentials
            api_key: API key (alternative to credentials)
        """
        super().__init__()
        self._name = "google_vision"

        if credentials_path:
            self.client = vision.ImageAnnotatorClient.from_service_account_json(
                credentials_path
            )
        else:
            # Uses credentials from environment or workload identity
            self.client = vision.ImageAnnotatorClient()

        logger.info("Google Vision OCR engine initialized")

    @property
    def name(self) -> str:
        return self._name

    def extract_text(self, image_path: str, preprocess: bool = True) -> str:
        """
        Extract text from image using Google Cloud Vision.

        Args:
            image_path: Path to input image
            preprocess: Whether to apply preprocessing (usually not needed for Vision)

        Returns:
            Extracted text string
        """
        if not self.validate_image(image_path):
            raise OCREngineError(f"Invalid image path: {image_path}")

        try:
            # Skip preprocessing for Google Vision - it handles most cases
            with io.open(image_path, 'rb') as f:
                image_content = f.read()

            image = vision.Image(content=image_content)

            # Use document_text_detection for better OCR results
            response = self.client.document_text_detection(image=image)

            if response.error:
                logger.error(f"Google Vision API error: {response.error}")
                raise OCREngineError(f"Vision API error: {response.error.message}")

            if not response.text_annotations:
                logger.info(f"No text found in image: {image_path}")
                return ""

            # First annotation contains full text
            full_text = response.text_annotations[0].description
            logger.info(f"Extracted {len(full_text)} characters from {image_path}")
            return full_text

        except OCREngineError:
            raise
        except Exception as e:
            logger.error(f"Google Vision OCR failed: {e}")
            raise OCREngineError(f"OCR extraction failed: {e}")

    def extract_text_and_regions(
        self, image_path: str, preprocess: bool = True
    ) -> Tuple[str, List[Dict]]:
        """
        Extract text with bounding box regions from Google Vision.

        Args:
            image_path: Path to input image
            preprocess: Whether to apply preprocessing

        Returns:
            Tuple of (full_text, regions_list)
        """
        if not self.validate_image(image_path):
            raise OCREngineError(f"Invalid image path: {image_path}")

        try:
            with io.open(image_path, 'rb') as f:
                image_content = f.read()

            image = vision.Image(content=image_content)

            # Use document_text_detection for full page OCR with blocks
            response = self.client.document_text_detection(image=image)

            if response.error:
                raise OCREngineError(f"Vision API error: {response.error.message}")

            if not response.text_annotations:
                return "", []

            # First annotation contains full text and structure
            full_text = response.text_annotations[0].description
            regions = []

            # Process pages for block-level detection
            if hasattr(response, 'full_text_annotation') and response.full_text_annotation:
                for page in response.full_text_annotation.pages:
                    for block in page.blocks:
                        block_text = ""
                        for paragraph in block.paragraphs:
                            para_text = ""
                            for word in paragraph.words:
                                word_text = "".join([
                                    symbol.text for symbol in word.symbols
                                ])
                                para_text += word_text + " "
                            block_text += para_text.strip() + "\n"

                        # Get bounding box
                        vertices = block.bounding_box.vertices
                        bbox = {
                            "x": vertices[0].x,
                            "y": vertices[0].y,
                            "width": vertices[2].x - vertices[0].x,
                            "height": vertices[2].y - vertices[0].y
                        }

                        regions.append({
                            "text": block_text.strip(),
                            "confidence": block.confidence if hasattr(block, 'confidence') else 0.0,
                            "bbox": bbox
                        })

            # Fallback if no structured data
            if not regions:
                for annotation in response.text_annotations[1:]:
                    text = annotation.description
                    vertices = annotation.bounding_poly.vertices
                    bbox = {
                        "x": vertices[0].x,
                        "y": vertices[0].y,
                        "width": vertices[2].x - vertices[0].x,
                        "height": vertices[2].y - vertices[0].y
                    }
                    regions.append({
                        "text": text,
                        "confidence": 0.0,
                        "bbox": bbox
                    })

            return full_text, regions

        except OCREngineError:
            raise
        except Exception as e:
            logger.error(f"Google Vision region extraction failed: {e}")
            raise OCREngineError(f"OCR region extraction failed: {e}")

    def extract_mrz(self, image_path: str) -> str:
        """
        Specialized MRZ extraction using Google Vision.

        Args:
            image_path: Path to passport image

        Returns:
            MRZ text
        """
        # For MRZ, we can use the same text extraction but filter characters
        text = self.extract_text(image_path, preprocess=False)

        # Extract MRZ-like lines (uppercase, numbers, <)
        mrz_lines = []
        for line in text.split("\n"):
            # Clean and filter for MRZ characters
            cleaned = ""
            for char in line.upper():
                if char in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789< ":
                    cleaned += char if char != " " else "<"
            cleaned = cleaned.replace("<", "<")
            # MRZ lines are typically 44 chars
            if len(cleaned.replace("<", "")) >= 30:  # At least 30 alphanumeric
                mrz_lines.append(cleaned[:44])

        return "\n".join(mrz_lines[:2])

    def detect_document(self, image_path: str) -> Dict:
        """
        Detect document type and boundaries.

        Args:
            image_path: Path to input image

        Returns:
            Dict with document bounds and type hints
        """
        if not self.validate_image(image_path):
            raise OCREngineError(f"Invalid image path: {image_path}")

        try:
            with io.open(image_path, 'rb') as f:
                image_content = f.read()

            image = vision.Image(content=image_content)

            # Use label detection to identify document type
            response = self.client.label_detection(
                image=image,
                max_results=10
            )

            labels = [
                {"description": label.description, "score": label.score}
                for label in response.label_annotations
            ]

            return {"labels": labels}

        except Exception as e:
            logger.error(f"Document detection failed: {e}")
            return {"labels": []}
