"""
Image Preprocessing Pipeline for OCR
OpenCV-based preprocessing to improve OCR accuracy
"""
import cv2
import numpy as np
from PIL import Image
import tempfile
import logging
from pathlib import Path
from typing import Optional

from app.core.exceptions import ImagePreprocessingError

logger = logging.getLogger(__name__)


class ImagePreprocessingPipeline:
    """
    OpenCV-based image preprocessing for OCR optimization.

    Pipeline steps:
    1. Load image
    2. Convert to grayscale
    3. Resize if too small (300 DPI minimum for OCR)
    4. Apply adaptive thresholding (document binarization)
    5. Remove noise (morphological operations)
    6. Deskew if needed
    7. Save to temp file for OCR engine
    """

    def __init__(
        self,
        target_dpi: int = 300,
        min_width: int = 800,
        min_height: int = 600,
        enable_deskew: bool = True,
        enable_denoise: bool = True
    ):
        """
        Initialize preprocessing pipeline.

        Args:
            target_dpi: Target DPI for OCR (default 300)
            min_width: Minimum image width in pixels
            min_height: Minimum image height in pixels
            enable_deskew: Whether to enable deskewing
            enable_denoise: Whether to enable denoising
        """
        self.target_dpi = target_dpi
        self.min_width = min_width
        self.min_height = min_height
        self.enable_deskew = enable_deskew
        self.enable_denoise = enable_denoise

    def process(self, image_path: str) -> str:
        """
        Process image through the full preprocessing pipeline.

        Args:
            image_path: Path to input image

        Returns:
            Path to preprocessed image

        Raises:
            ImagePreprocessingError: If preprocessing fails
        """
        try:
            # Step 1: Load image
            img = cv2.imread(image_path)
            if img is None:
                raise ImagePreprocessingError(f"Failed to load image: {image_path}")

            logger.debug(f"Loaded image: {img.shape}")

            # Step 2: Convert to grayscale
            gray = self._to_grayscale(img)

            # Step 3: Resize if needed
            gray = self._resize_if_needed(gray)

            # Step 4: Apply adaptive thresholding
            binary = self._apply_threshold(gray)

            # Step 5: Remove noise
            if self.enable_denoise:
                binary = self._denoise(binary)

            # Step 6: Deskew
            if self.enable_deskew:
                binary = self._deskew_image(binary)

            # Step 7: Save to temp file
            output_path = self._save_processed(binary)

            logger.debug(f"Preprocessed image saved to: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Preprocessing failed: {e}")
            raise ImagePreprocessingError(f"Image preprocessing failed: {e}")

    def _to_grayscale(self, img: np.ndarray) -> np.ndarray:
        """Convert image to grayscale."""
        if len(img.shape) == 3:
            return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        return img

    def _resize_if_needed(self, gray: np.ndarray) -> np.ndarray:
        """Resize image if below minimum dimensions."""
        h, w = gray.shape

        if w < self.min_width or h < self.min_height:
            scale_w = self.min_width / w if w < self.min_width else 1.0
            scale_h = self.min_height / h if h < self.min_height else 1.0
            scale = max(scale_w, scale_h)

            new_width = int(w * scale)
            new_height = int(h * scale)

            gray = cv2.resize(
                gray,
                (new_width, new_height),
                interpolation=cv2.INTER_CUBIC
            )
            logger.debug(f"Resized image from {w}x{h} to {new_width}x{new_height}")

        return gray

    def _apply_threshold(self, gray: np.ndarray) -> np.ndarray:
        """
        Apply adaptive thresholding for document binarization.
        Better than simple thresholding for documents with varying lighting.
        """
        # CLAHE for contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Adaptive thresholding
        binary = cv2.adaptiveThreshold(
            enhanced,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY,
            11,  # Block size (odd number)
            2    # Constant subtracted from mean
        )

        return binary

    def _denoise(self, binary: np.ndarray) -> np.ndarray:
        """Remove noise using morphological operations."""
        # Define kernel for closing
        kernel = np.ones((1, 1), np.uint8)

        # Morphological closing to fill small gaps
        cleaned = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)

        # Morphological opening to remove small noise
        kernel_open = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, kernel_open)

        return cleaned

    def _deskew_image(self, binary: np.ndarray) -> np.ndarray:
        """
        Detect and correct image skew using Hough line detection.
        Returns deskewed image.
        """
        try:
            # Get edges for line detection
            edges = cv2.Canny(binary, 50, 150, apertureSize=3)

            # Detect lines using Hough transform
            lines = cv2.HoughLinesP(
                edges,
                1,
                np.pi / 180,
                threshold=100,
                minLineLength=100,
                maxLineGap=10
            )

            if lines is None or len(lines) == 0:
                logger.debug("No lines detected for deskewing")
                return binary

            # Calculate average angle
            angles = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                angle = np.arctan2(y2 - y1, x2 - x1) * 180 / np.pi
                angles.append(angle)

            median_angle = np.median(angles)

            # Only deskew if angle is significant (> 0.5 degrees)
            if abs(median_angle) > 0.5:
                # Rotate image
                h, w = binary.shape
                center = (w // 2, h // 2)
                rotation_matrix = cv2.getRotationMatrix2D(
                    center,
                    median_angle,
                    1.0
                )
                rotated = cv2.warpAffine(
                    binary,
                    rotation_matrix,
                    (w, h),
                    flags=cv2.INTER_CUBIC,
                    borderMode=cv2.BORDER_REPLICATE
                )
                logger.debug(f"Deskewed by {median_angle:.2f} degrees")
                return rotated

        except Exception as e:
            logger.warning(f"Deskew failed: {e}")

        return binary

    def _save_processed(self, binary: np.ndarray) -> str:
        """Save processed image to temporary file."""
        temp_file = tempfile.NamedTemporaryFile(
            suffix=".png",
            delete=False
        )
        temp_path = temp_file.name
        temp_file.close()

        cv2.imwrite(temp_path, binary)
        return temp_path

    def quick_preprocess(self, image_path: str) -> str:
        """
        Quick preprocessing - just grayscale and threshold.
        Faster for cases where full preprocessing isn't needed.
        """
        try:
            img = cv2.imread(image_path)
            if img is None:
                raise ImagePreprocessingError(f"Failed to load image: {image_path}")

            gray = self._to_grayscale(img)
            gray = self._resize_if_needed(gray)

            # Simple but effective threshold for documents
            _, binary = cv2.threshold(
                gray,
                0,
                255,
                cv2.THRESH_BINARY + cv2.THRESH_OTSU
            )

            return self._save_processed(binary)

        except Exception as e:
            logger.error(f"Quick preprocessing failed: {e}")
            raise ImagePreprocessingError(f"Quick preprocessing failed: {e}")
