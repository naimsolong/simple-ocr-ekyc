"""
OCR Engine Selector - Strategy Pattern Factory
Toggles between Tesseract and Google Vision based on configuration
"""
from typing import Optional
import logging

from app.services.ocr.base import BaseOCREngine
from app.services.ocr.tesseract import TesseractOCREngine
from app.services.ocr.google_vision import GoogleVisionOCREngine
from app.core.exceptions import OCREngineError
from app.config import settings

logger = logging.getLogger(__name__)


class OCREngineSelector:
    """
    Factory/selector for OCR engines based on feature flag configuration.

    Usage:
        engine = OCREngineSelector.get_engine()
        text = engine.extract_text("path/to/image.jpg")

    To switch engines at runtime:
        OCREngineSelector.reload_engine("google_vision")
    """

    _engines: dict[str, BaseOCREngine] = {}
    _current_engine_type: Optional[str] = None

    @classmethod
    def get_engine(cls, engine_type: Optional[str] = None) -> BaseOCREngine:
        """
        Get OCR engine instance by type.
        If engine_type is None, uses settings.OCR_ENGINE.

        Args:
            engine_type: "tesseract" or "google_vision"

        Returns:
            OCR engine instance

        Raises:
            ValueError: If engine type is not supported
        """
        if engine_type is None:
            engine_type = settings.OCR_ENGINE

        # Return cached engine if same type
        if engine_type == cls._current_engine_type and engine_type in cls._engines:
            return cls._engines[engine_type]

        # Create new engine instance
        if engine_type == "tesseract":
            engine = TesseractOCREngine(
                tesseract_cmd=settings.TESSERACT_CMD if settings.TESSERACT_CMD else None
            )
        elif engine_type == "google_vision":
            engine = GoogleVisionOCREngine(
                credentials_path=settings.GOOGLE_APPLICATION_CREDENTIALS or None
            )
        else:
            raise ValueError(
                f"Unknown OCR engine: {engine_type}. "
                f"Supported: 'tesseract', 'google_vision'"
            )

        # Cache the engine
        cls._engines[engine_type] = engine
        cls._current_engine_type = engine_type

        logger.info(f"OCR engine selected: {engine_type}")
        return engine

    @classmethod
    def reload_engine(cls, engine_type: Optional[str] = None) -> BaseOCREngine:
        """
        Force reload of OCR engine (useful when switching).

        Args:
            engine_type: Engine type to reload

        Returns:
            New OCR engine instance
        """
        if engine_type is None:
            engine_type = settings.OCR_ENGINE

        # Clear cached engine
        if engine_type in cls._engines:
            logger.info(f"Clearing cached engine: {engine_type}")
            del cls._engines[engine_type]

        # Also clear current if switching
        if cls._current_engine_type and cls._current_engine_type != engine_type:
            if cls._current_engine_type in cls._engines:
                del cls._engines[cls._current_engine_type]

        cls._current_engine_type = None

        return cls.get_engine(engine_type)

    @classmethod
    def get_current_engine_name(cls) -> str:
        """Get the name of the currently active engine."""
        if cls._current_engine_type is None:
            return settings.OCR_ENGINE
        return cls._current_engine_type

    @classmethod
    def list_available_engines(cls) -> list[str]:
        """List all available engine types."""
        return ["tesseract", "google_vision"]

    @classmethod
    def is_engine_available(cls, engine_type: str) -> bool:
        """
        Check if an engine type is available (dependencies satisfied).

        Args:
            engine_type: Engine type to check

        Returns:
            True if engine can be instantiated
        """
        try:
            if engine_type == "tesseract":
                import pytesseract
                pytesseract.get_tesseract_version()
                return True
            elif engine_type == "google_vision":
                from google.cloud import vision
                return True
            return False
        except Exception as e:
            logger.warning(f"Engine {engine_type} not available: {e}")
            return False


def get_ocr_engine() -> BaseOCREngine:
    """
    Convenience function to get the configured OCR engine.
    Recommended usage in application code.
    """
    return OCREngineSelector.get_engine()
