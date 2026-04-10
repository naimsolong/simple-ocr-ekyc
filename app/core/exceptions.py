"""
Custom Exceptions for E-KYC OCR System
"""


class EKCError(Exception):
    """Base exception for E-KYC system."""
    def __init__(self, message: str, details: str = None):
        self.message = message
        self.details = details
        super().__init__(self.message)


class OCREngineError(EKCError):
    """Raised when OCR processing fails."""
    pass


class ImagePreprocessingError(EKCError):
    """Raised when image preprocessing fails."""
    pass


class ParsingError(EKCError):
    """Raised when data parsing fails."""
    pass


class NRICValidationError(ParsingError):
    """Raised when NRIC validation fails."""
    pass


class MRZParsingError(ParsingError):
    """Raised when MRZ parsing fails."""
    pass


class LivenessError(EKCError):
    """Raised when liveness check fails."""
    pass


class FaceDetectionError(LivenessError):
    """Raised when face detection fails."""
    pass


class StorageError(EKCError):
    """Raised when file storage operations fail."""
    pass


class VerificationNotFoundError(EKCError):
    """Raised when verification ID is not found."""
    pass


class InvalidDocumentTypeError(EKCError):
    """Raised when document type is invalid."""
    pass
