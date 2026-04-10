"""
Tesseract OCR Engine Implementation
Self-hosted OCR using Tesseract 5
"""
import pytesseract
import cv2
import numpy as np
from PIL import Image
from typing import Tuple, List, Dict
import tempfile
import logging

from app.services.ocr.base import BaseOCREngine
from app.core.exceptions import OCREngineError

logger = logging.getLogger(__name__)


class TesseractOCREngine(BaseOCREngine):
    """
    Tesseract 5 OCR engine implementation.

    Requires:
    - Tesseract 5 installed on system
    - Language data files for English and Malay (eng+mys)
    """

    def __init__(
        self,
        tesseract_cmd: str = None,
        lang: str = "eng+mys",
        config: str = "--oem 3 --psm 6"
    ):
        """
        Initialize Tesseract OCR engine.

        Args:
            tesseract_cmd: Path to tesseract binary (auto-detected if None)
            lang: Language codes for OCR (default: eng+mys for English + Malay)
            config: Tesseract configuration options
        """
        super().__init__()
        self._name = "tesseract"

        # Configure tesseract path
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

        self.lang = lang
        self.config = config

        # Verify tesseract is available
        try:
            pytesseract.get_tesseract_version()
            logger.info(f"Tesseract version: {pytesseract.get_tesseract_version()}")
        except Exception as e:
            logger.warning(f"Tesseract not fully verified: {e}")

    @property
    def name(self) -> str:
        return self._name

    def extract_text(self, image_path: str, preprocess: bool = True) -> str:
        """
        Extract text from image using Tesseract OCR.

        Args:
            image_path: Path to input image
            preprocess: Whether to apply image preprocessing

        Returns:
            Extracted text string
        """
        if not self.validate_image(image_path):
            raise OCREngineError(f"Invalid image path: {image_path}")

        try:
            processed_path = self.preprocess_image(image_path) if preprocess else image_path

            # Read image with OpenCV for processing
            img = cv2.imread(processed_path)

            if img is None:
                raise OCREngineError(f"Failed to read image: {image_path}")

            # Convert to grayscale
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # Perform OCR
            text = pytesseract.image_to_string(
                gray,
                lang=self.lang,
                config=self.config
            )

            logger.info(f"Extracted {len(text)} characters from {image_path}")
            return text.strip()

        except Exception as e:
            logger.error(f"Tesseract OCR failed: {e}")
            raise OCREngineError(f"OCR extraction failed: {e}")

    def extract_text_and_regions(
        self, image_path: str, preprocess: bool = True
    ) -> Tuple[str, List[Dict]]:
        """
        Extract text with bounding box regions.

        Args:
            image_path: Path to input image
            preprocess: Whether to apply preprocessing

        Returns:
            Tuple of (full_text, regions_list)
        """
        if not self.validate_image(image_path):
            raise OCREngineError(f"Invalid image path: {image_path}")

        try:
            processed_path = self.preprocess_image(image_path) if preprocess else image_path

            img = cv2.imread(processed_path)
            if img is None:
                raise OCREngineError(f"Failed to read image: {image_path}")

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # Get detailed OCR data with bounding boxes
            data = pytesseract.image_to_data(
                gray,
                lang=self.lang,
                config=self.config,
                output_type=pytesseract.Output.DICT
            )

            # Extract regions with text
            regions = []
            full_text_parts = []
            n_boxes = len(data['text'])

            for i in range(n_boxes):
                text = data['text'][i].strip()
                if text:
                    confidence = float(data['conf'][i]) / 100.0
                    if confidence > 0:  # Filter out low confidence
                        bbox = (
                            data['left'][i],
                            data['top'][i],
                            data['width'][i],
                            data['height'][i]
                        )
                        regions.append({
                            "text": text,
                            "confidence": confidence,
                            "bbox": bbox
                        })
                        full_text_parts.append(text)

            full_text = " ".join(full_text_parts)
            return full_text, regions

        except Exception as e:
            logger.error(f"Tesseract region extraction failed: {e}")
            raise OCREngineError(f"OCR region extraction failed: {e}")

    def extract_mrz(self, image_path: str) -> str:
        """
        Specialized MRZ (Machine Readable Zone) extraction for passports.

        Args:
            image_path: Path to passport image

        Returns:
            MRZ text (typically 2 lines of 44 characters each)
        """
        if not self.validate_image(image_path):
            raise OCREngineError(f"Invalid image path: {image_path}")

        try:
            img = cv2.imread(image_path)
            if img is None:
                raise OCREngineError(f"Failed to read image: {image_path}")

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

            # MRZ-specific configuration
            mrz_config = "--oem 3 --psm 6 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<"

            text = pytesseract.image_to_string(
                gray,
                lang="eng",
                config=mrz_config
            )

            # Extract MRZ lines (2 lines of 44 chars)
            mrz_lines = []
            for line in text.split("\n"):
                line = line.strip().replace(" ", "<")
                # MRZ should be 44 chars per line for TD3 format
                if len(line) >= 30:  # Minimum for MRZ
                    mrz_lines.append(line[:44])

            return "\n".join(mrz_lines[:2])  # Return first 2 MRZ-like lines

        except Exception as e:
            logger.error(f"MRZ extraction failed: {e}")
            raise OCREngineError(f"MRZ extraction failed: {e}")
