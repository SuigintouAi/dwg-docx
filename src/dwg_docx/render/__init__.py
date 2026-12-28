"""Preview generation without importing plotting libraries in the client."""

import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

from .. import _limits
from ..errors import PreviewError


def _strings(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _result(folder):
    invalid = PreviewError("Missing or malformed renderer output", code="renderer-result")
    try:
        raw = _limits.read_bounded(folder / "result.json", _limits.MIB, invalid)
        meta = json.loads(raw.decode("utf8"))
        if not isinstance(meta, dict):
            raise invalid
        if "error" in meta:
            if not (
                isinstance(meta["error"], str)
                and meta["error"]
                and isinstance(meta["message"], str)
                and _strings(meta["details"])
            ):
                raise invalid
            raise PreviewError(meta["message"], code=meta["error"], details=meta["details"])
        if not isinstance(meta["reject"], bool) or not _strings(meta["alerts"]):
            raise invalid
        if meta["reject"]:
            raise PreviewError(
                "Preview rejected: " + ", ".join(meta["alerts"]),
                code="preview-rejected",
                details=meta["alerts"],
            )
        pixels = meta["pixels"]
        if not (
            isinstance(pixels, list)
            and len(pixels) == 2
            and all(type(n) is int and 0 < n <= 3000 for n in pixels)
            and 1 <= pixels[0] / pixels[1] <= 2
            and _strings(meta["font_used"])
            and _strings(meta["font_changes"])
            and isinstance(meta["output"], str)
        ):
            raise invalid
        png = _limits.read_bounded(folder / "image.png", 48 * _limits.MIB, invalid)
    except (FileNotFoundError, KeyError, ValueError, RecursionError) as exc:
        raise invalid from exc
    if hashlib.sha256(png).hexdigest() != meta["output"]:
        raise PreviewError("Preview checksum mismatch", code="renderer-checksum")
    if not (
        len(png) >= 24
        and png.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
        and struct.unpack_from(">II", png, 16) == tuple(pixels)
    ):
        raise invalid
    return png, meta


def preview(data: bytes, font_dir=None):
    if len(data) > _limits.DWG_BYTES:
        raise PreviewError(f"DWG exceeds {_limits.DWG_BYTES} bytes", code="dwg-too-large")
    if not _limits.has_dwg_header(data):
        raise PreviewError("Missing or invalid DWG header or payload", code="invalid-dwg")
    if data[:6] not in (b"AC1027", b"AC1032"):
        raise PreviewError("Expected an AC1027 or AC1032 DWG", code="unsupported-version")
    fonts = Path(font_dir).resolve(strict=True) if font_dir is not None else None
    if fonts is not None and not fonts.is_dir():
        raise NotADirectoryError(fonts)
    with tempfile.TemporaryDirectory(prefix="dwg-preview-") as tmp:
        folder = Path(tmp)
        (folder / "source.dwg").write_bytes(data)
        env = dict(
            os.environ,
            DWG_DOCX_CHILD="1",
            DWG_DOCX_FONTS=str(fonts or ""),
            MPLCONFIGDIR=tmp,
            MPLBACKEND="Agg",
            OPENBLAS_NUM_THREADS="1",
            OMP_NUM_THREADS="1",
        )
        try:
            run = subprocess.run(
                [sys.executable, "-I", "-B", "-X", "utf8", "-m", "dwg_docx.render._worker"],
                cwd=folder,
                env=env,
                timeout=120,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
        except subprocess.TimeoutExpired as exc:
            raise PreviewError(
                "DWG preview timed out after 120 seconds", code="renderer-timeout"
            ) from exc
        if run.returncode:
            raise PreviewError(
                f"Renderer exited with {run.returncode}",
                code="renderer-exit",
                details=(str(run.returncode),),
            )
        return _result(folder)
