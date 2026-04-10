"""Unit tests for OCR engine abstraction."""
import pytest
from unittest.mock import patch, MagicMock
from app.services.ocr.engine import OCREngineSelector
from app.services.ocr.base import BaseOCREngine
from app.services.ocr.tesseract import TesseractOCREngine


class TestOCREngineSelector:
    """Test OCR engine selector."""

    def test_get_tesseract_engine(self):
        """Test getting tesseract engine."""
        engine = OCREngineSelector.get_engine("tesseract")
        assert isinstance(engine, TesseractOCREngine)

    @patch('app.services.ocr.google_vision.GoogleVisionOCREngine')
    def test_get_google_vision_engine(self, mock_gv):
        """Test getting Google Vision engine."""
        # Setup mock
        mock_instance = MagicMock()
        mock_gv.return_value = mock_instance

        engine = OCREngineSelector.get_engine("google_vision")
        assert mock_gv.called

    def test_get_engine_invalid(self):
        """Test that invalid engine returns tesseract by default."""
        engine = OCREngineSelector.get_engine("invalid_engine")
        assert isinstance(engine, TesseractOCREngine)

    def test_get_current_engine_name(self):
        """Test getting current engine name from settings."""
        name = OCREngineSelector.get_current_engine_name()
        assert name in ["tesseract", "google_vision"]

    def test_is_engine_available_tesseract(self):
        """Test tesseract availability check."""
        available = OCREngineSelector.is_engine_available("tesseract")
        assert isinstance(available, bool)


class TestTesseractOCREngine:
    """Test Tesseract OCR engine."""

    def setup_method(self):
        """Set up test fixtures."""
        self.engine = TesseractOCREngine()

    def test_engine_name(self):
        """Test engine name property."""
        assert self.engine.name == "tesseract"

    @patch('pytesseract.image_to_string')
    @patch('cv2.imread')
    def test_extract_text_with_preprocessing(self, mock_imread, mock_ocr):
        """Test text extraction with preprocessing."""
        # Setup mocks
        mock_image = MagicMock()
        mock_imread.return_value = mock_image
        mock_ocr.return_value = "Test extracted text"

        result = self.engine.extract_text("/fake/path.jpg", preprocess=True)
        assert result == "Test extracted text"
        mock_imread.assert_called_once()

    @patch('pytesseract.image_to_string')
    @patch('cv2.imread')
    def test_extract_text_without_preprocessing(self, mock_imread, mock_ocr):
        """Test text extraction without preprocessing."""
        mock_imread.return_value = None
        mock_ocr.return_value = ""

        result = self.engine.extract_text("/fake/path.jpg", preprocess=False)
        assert result == ""

    @patch('pytesseract.image_to_string')
    @patch('cv2.imread')
    def test_extract_text_file_not_found(self, mock_imread, mock_ocr):
        """Test handling of missing file."""
        mock_imread.return_value = None

        result = self.engine.extract_text("/nonexistent/file.jpg", preprocess=True)
        assert result == ""
