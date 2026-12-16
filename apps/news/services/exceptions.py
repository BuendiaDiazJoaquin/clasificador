class NewsExtractionError(Exception):
    """Base error for news extraction."""


class UnsafeURLError(NewsExtractionError):
    """Raised when a URL is not allowed."""


class EmptyNewsContentError(NewsExtractionError):
    """Raised when no usable article content was extracted."""
