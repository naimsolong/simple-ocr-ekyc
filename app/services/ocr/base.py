"""
OCR Engine Abstraction - Base Interface
Strategy Pattern for Tesseract and Google Vision
"""
from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable, List, Dict, Tuple
import logging

logger = logging.getLogger(__name__)


@runtime_checkable
class OCREngine(Protocol):
    """Protocol defining the OCR engine interface."""

    @property
    def name(self) -> str: ...

    @property
    def supported_document_types(self) -> List[str]: ...

    def extract_text(self, image_path: str, preprocess: bool = True) -> str: ...

    def extract_text_and_regions(
        self, image_path: str, preprocess: bool = True
    ) -> Tuple[str, List[Dict]]: ...


class BaseOCREngine(ABC):
    """
    Abstract base class for OCR engines.
    All OCR implementations should inherit from this class.
    """

    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of the OCR engine."""
        pass

    @property
    def supported_document_types(self) -> List[str]:
        """Return list of supported document types."""
        return ["ic_front", "ic_back", "passport"]

    @abstractmethod
    def extract_text(self, image_path: str, preprocess: bool = True) -> str:
        """
        Extract text from an image.

        Args:
            image_path: Path to the image file
            preprocess: Whether to apply preprocessing (default: True)

        Returns:
            Extracted text string
        """
        pass

    def extract_text_and_regions(
        self, image_path: str, preprocess: bool = True
    ) -> Tuple[str, List[Dict]]:
        """
        Extract text with bounding box regions.

        Args:
            image_path: Path to the image file
            preprocess: Whether to apply preprocessing

        Returns:
            Tuple of (extracted_text, list of region dicts with text, confidence, bbox)
        """
        # Default implementation - subclasses can override for better performance
        text = self.extract_text(image_path, preprocess)
        regions = [{"text": text, "confidence": 0.0, "bbox": None}]
        return text, regions

    def preprocess_image(self, image_path: str) -> str:
        """
        Preprocess image for better OCR accuracy.
        Returns path to preprocessed image.

        Args:
            image_path: Path to original image

        Returns:
            Path to preprocessed image
        """
        from app.services.preprocessing.pipeline import ImagePreprocessingPipeline

        pipeline = ImagePreprocessingPipeline()
        return pipeline.process(image_path)

    def validate_image(self, image_path: str) -> bool:
        """
        Validate that image exists and is readable.

        Args:
            image_path: Path to image file

        Returns:
            True if valid, False otherwise
        """
        from pathlib import Path

        path = Path(image_path)
        if not path.exists():
            self.logger.error(f"Image file does not exist: {image_path}")
            return False
        if not path.is_file():
            self.logger.error(f"Path is not a file: {image_path}")
            return False
        return True
