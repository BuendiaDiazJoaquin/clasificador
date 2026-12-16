class DocumentExtractionError(Exception):
    """Base error for document extraction."""


class UnsupportedDocumentError(DocumentExtractionError):
    """Raised when the file type is not supported."""


class EmptyDocumentError(DocumentExtractionError):
    """Raised when no usable text was extracted."""
