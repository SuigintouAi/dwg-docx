"""Load the bundled storage writer once per write, before rendering."""

import os
from collections.abc import Callable
from importlib import import_module

from .errors import StorageError

_SIGNATURE = bytes.fromhex("d0cf11e0a1b11ae1")
Writer = Callable[[bytes], bytes]


def select_writer() -> Writer:
    """Readers never load the extension. Never retry a failed write."""
    if os.environ.get("DWG_DOCX_WRITER", "auto") not in ("auto", "rust"):
        raise StorageError(
            "Remove DWG_DOCX_WRITER. Only the bundled Rust writer is available.",
            code="writer-unavailable",
        )
    try:
        backend = import_module("dwg_docx._native")
    except (ImportError, OSError) as exc:
        raise StorageError(
            "Cannot load the bundled writer. Reinstall a compatible dwg-docx wheel.",
            code="writer-unavailable",
        ) from exc
    build = getattr(backend, "build_ole", None)
    if getattr(backend, "API_VERSION", None) != 1 or not callable(build):
        raise StorageError("Incompatible bundled writer.", code="writer-unavailable")

    def write(data: bytes) -> bytes:
        try:
            blob = build(data)
        except (ValueError, TypeError, RuntimeError, OSError) as exc:
            raise StorageError("Could not build the embedded drawing with Rust.") from exc
        # Rust verifies the three streams and class ID. The DOCX reader separately
        # recovers and compares Contents before publishing the destination.
        if not isinstance(blob, bytes) or not blob.startswith(_SIGNATURE) or len(blob) % 512:
            raise StorageError("Invalid compound storage returned by the bundled writer.")
        return blob

    return write
