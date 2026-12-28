"""Bounds for this in-memory implementation, independent of installed RAM."""

import os
import re
from pathlib import Path

from .errors import DocumentError, PreviewError

MIB = 1024 * 1024
DWG_BYTES = 64 * MIB
DOCX_BYTES = 512 * MIB
UNPACKED_BYTES = 512 * MIB
TOTAL_DWG_BYTES = 512 * MIB
ZIP_MEMBERS = 10_000


def has_dwg_header(data):
    """Lightweight recognition only. Extraction does not decode the model."""
    if len(data) < 256 or not re.fullmatch(rb"AC10\d{2}", data[:6]):
        return False
    if data[:6] in (b"AC1027", b"AC1032") and data[6:11] != bytes(5):
        return False
    return any(memoryview(data)[11:])


def read_bounded(path, limit, error):
    """Check the opened file, then read at most its original size plus one byte."""
    with Path(path).open("rb") as stream:
        size = os.fstat(stream.fileno()).st_size
        if size > limit:
            raise error
        data = stream.read(size + 1)
        if len(data) > limit:
            raise error
        if len(data) != size:
            raise OSError(f"Input size changed during read of {path}")
    return data


def read_document(path):
    return read_bounded(
        path,
        DOCX_BYTES,
        DocumentError(f"DOCX exceeds {DOCX_BYTES} bytes", code="docx-too-large"),
    )


def read_drawing(path):
    return read_bounded(
        path,
        DWG_BYTES,
        PreviewError(f"DWG exceeds {DWG_BYTES} bytes", code="dwg-too-large"),
    )


def check_package(count, total):
    if count > ZIP_MEMBERS:
        raise DocumentError(f"DOCX exceeds {ZIP_MEMBERS} members", code="too-many-parts")
    if total > UNPACKED_BYTES:
        raise DocumentError(
            f"Unpacked DOCX exceeds {UNPACKED_BYTES} bytes", code="unpacked-too-large"
        )
