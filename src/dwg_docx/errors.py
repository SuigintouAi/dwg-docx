"""Public call failures. Native file errors keep their standard Python types."""

from contextlib import contextmanager
from pathlib import Path


class DrawingError(Exception):
    """Base class for DWG/DOCX processing errors."""

    default_code = "drawing-error"

    def __init__(self, message="", *, code=None, details=()):
        super().__init__(message)
        self.code = code or self.default_code
        self.details = tuple(details)
        self.source: Path | None = None
        self.index: int | None = None


@contextmanager
def input_context(source=None, *, index=None):
    """Keep the innermost input and drawing index without replacing the exception."""
    try:
        yield
    except DrawingError as exc:
        if source is not None and exc.source is None:
            exc.source = Path(source).absolute()
            exc.add_note(f"Input {exc.source}")
        if index is not None and exc.index is None:
            exc.index = index
            exc.add_note(f"Drawing index {index}")
        raise


class DocumentError(DrawingError):
    """Malformed, unsupported or ambiguous document structure."""

    default_code = "invalid-document"


class StorageError(DrawingError):
    """Invalid embedded storage or a failure in its creation."""

    default_code = "invalid-storage"


class PreviewError(DrawingError):
    """A usable preview could not be generated for this drawing."""

    default_code = "preview-failed"


class PreviewWarning(UserWarning):
    """A recoverable preview limitation, such as subpixel labels or a damaged image."""


class LocationError(DrawingError):
    """The given insertion position is invalid or occupied."""

    default_code = "invalid-location"
