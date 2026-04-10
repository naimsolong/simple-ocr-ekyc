"""
Liveness Detection Service
Face comparison between document photo and selfie
"""
import logging
from typing import Optional, Tuple, Dict
from pathlib import Path
import numpy as np
import cv2

from app.core.exceptions import FaceDetectionError, LivenessError
from app.config import settings

logger = logging.getLogger(__name__)


class LivenessChecker:
    """
    Liveness detection using face comparison.

    Uses face_recognition library for:
    1. Face detection in images
    2. Face encoding (128-dimensional vector)
    3. Face comparison (Euclidean distance)

    For production, consider adding:
    - Liveness detection (blink, head movement)
    - Anti-spoofing (print/display attack detection)
    - Face quality assessment
    """

    def __init__(self, threshold: float = None):
        """
        Initialize liveness checker.

        Args:
            threshold: Match threshold (default from settings)
        """
        self.threshold = threshold or settings.LIVENESS_THRESHOLD
        self.logger = logging.getLogger(__name__)
        self._face_recognition = None

    @property
    def face_recognition(self):
        """Lazy load face_recognition to avoid import overhead."""
        if self._face_recognition is None:
            import face_recognition
            self._face_recognition = face_recognition
        return self._face_recognition

    def compare_faces(
        self,
        reference_image_path: str,
        selfie_image_path: str
    ) -> Dict:
        """
        Compare face in reference image (e.g., IC photo) with selfie.

        Args:
            reference_image_path: Path to reference image (e.g., IC with photo)
            selfie_image_path: Path to selfie image

        Returns:
            Dict with comparison results:
            - match_score: 0.0 to 1.0 (1.0 = perfect match)
            - confidence: Overall confidence in the result
            - liveness_passed: Boolean
            - face_detected_reference: Whether face was found in reference
            - face_detected_selfie: Whether face was found in selfie
        """
        result = {
            "match_score": 0.0,
            "confidence": 0.0,
            "liveness_passed": False,
            "face_detected_reference": False,
            "face_detected_selfie": False,
            "error": None
        }

        try:
            # Load reference image
            reference_image = self._load_image(reference_image_path)
            if reference_image is None:
                result["error"] = "Failed to load reference image"
                return result

            # Load selfie image
            selfie_image = self._load_image(selfie_image_path)
            if selfie_image is None:
                result["error"] = "Failed to load selfie image"
                return result

            # Get face encodings
            reference_encoding = self._encode_face(reference_image)
            selfie_encoding = self._encode_face(selfie_image)

            if reference_encoding is None:
                result["error"] = "No face detected in reference image"
                return result

            if selfie_encoding is None:
                result["error"] = "No face detected in selfie image"
                return result

            result["face_detected_reference"] = True
            result["face_detected_selfie"] = True

            # Calculate face distance (lower = better match)
            face_distance = self._compute_face_distance(reference_encoding, selfie_encoding)

            # Convert distance to similarity score (0-1)
            # face_recognition distance is 0-1 where 0 = exact match
            match_score = max(0.0, 1.0 - face_distance)
            result["match_score"] = match_score

            # Determine if liveness check passed
            result["liveness_passed"] = match_score >= self.threshold

            # Calculate confidence based on how clear the faces are
            # This is simplified - real implementation would check face quality
            result["confidence"] = match_score * 0.8 + 0.2  # Add baseline confidence

            self.logger.info(
                f"Face comparison: score={match_score:.3f}, "
                f"passed={result['liveness_passed']}, "
                f"threshold={self.threshold}"
            )

        except Exception as e:
            self.logger.error(f"Face comparison failed: {e}")
            result["error"] = str(e)

        return result

    def _load_image(self, image_path: str) -> Optional[np.ndarray]:
        """Load image from file."""
        try:
            img = cv2.imread(image_path)
            if img is None:
                return None
            # Convert BGR to RGB for face_recognition
            return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        except Exception as e:
            self.logger.error(f"Failed to load image {image_path}: {e}")
            return None

    def _encode_face(self, image: np.ndarray) -> Optional[np.ndarray]:
        """
        Encode face in image to 128-dimensional vector.

        Args:
            image: RGB image array

        Returns:
            Face encoding or None if no face detected
        """
        try:
            # Detect face locations
            face_locations = self.face_recognition.face_locations(image)

            if not face_locations:
                self.logger.debug("No face detected in image")
                return None

            # Encode the first face found
            encodings = self.face_recognition.face_encodings(image, face_locations)

            if encodings:
                return encodings[0]

            return None

        except Exception as e:
            self.logger.error(f"Face encoding failed: {e}")
            return None

    def _compute_face_distance(
        self,
        encoding1: np.ndarray,
        encoding2: np.ndarray
    ) -> float:
        """
        Compute Euclidean distance between two face encodings.

        Args:
            encoding1: First face encoding
            encoding2: Second face encoding

        Returns:
            Distance (0-1, where 0 = identical)
        """
        return np.linalg.norm(encoding1 - encoding2)

    def extract_face_image(
        self,
        source_image_path: str,
        output_path: str = None
    ) -> Optional[str]:
        """
        Extract face from source image and save.

        Args:
            source_image_path: Path to source image
            output_path: Path to save extracted face (optional)

        Returns:
            Path to extracted face image, or None if failed
        """
        try:
            image = self._load_image(source_image_path)
            if image is None:
                return None

            face_locations = self.face_recognition.face_locations(image)

            if not face_locations:
                return None

            # Get the first face bounding box
            top, right, bottom, left = face_locations[0]

            # Add some padding around the face
            h, w = image.shape[:2]
            pad = int((bottom - top) * 0.3)
            top = max(0, top - pad)
            bottom = min(h, bottom + pad)
            left = max(0, left - pad)
            right = min(w, right + pad)

            # Extract face
            face_image = image[top:bottom, left:right]

            # Convert back to BGR for saving
            face_bgr = cv2.cvtColor(face_image, cv2.COLOR_RGB2BGR)

            # Determine output path
            if output_path is None:
                import tempfile
                temp_file = tempfile.NamedTemporaryFile(
                    suffix=".jpg",
                    delete=False
                )
                output_path = temp_file.name

            # Save face image
            cv2.imwrite(output_path, face_bgr)

            self.logger.debug(f"Extracted face to: {output_path}")
            return output_path

        except Exception as e:
            self.logger.error(f"Face extraction failed: {e}")
            return None

    def detect_multiple_faces(self, image_path: str) -> int:
        """
        Detect number of faces in an image.

        Args:
            image_path: Path to image

        Returns:
            Number of faces detected
        """
        try:
            image = self._load_image(image_path)
            if image is None:
                return 0

            face_locations = self.face_recognition.face_locations(image)
            return len(face_locations)

        except Exception as e:
            self.logger.error(f"Face detection failed: {e}")
            return 0


def check_liveness(
    reference_image_path: str,
    selfie_image_path: str,
    threshold: float = None
) -> Dict:
    """
    Convenience function for liveness check.

    Args:
        reference_image_path: Path to document photo
        selfie_image_path: Path to selfie
        threshold: Match threshold (optional)

    Returns:
        Liveness check result dict
    """
    checker = LivenessChecker(threshold)
    return checker.compare_faces(reference_image_path, selfie_image_path)
