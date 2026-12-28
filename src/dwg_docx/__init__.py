"""Generate, embed and recover DWG drawings in Word documents."""

from .api import create_docx, extract_dwgs, fit_drawings, insert_dwg, list_drawings
from .errors import (
    DocumentError,
    DrawingError,
    LocationError,
    PreviewError,
    PreviewWarning,
    StorageError,
)
from .models import Drawing, FitResult, InsertResult, Paragraph, TableCell

__all__ = [
    "create_docx",
    "insert_dwg",
    "list_drawings",
    "extract_dwgs",
    "fit_drawings",
    "Drawing",
    "Paragraph",
    "TableCell",
    "InsertResult",
    "FitResult",
    "DrawingError",
    "DocumentError",
    "LocationError",
    "PreviewError",
    "PreviewWarning",
    "StorageError",
]
