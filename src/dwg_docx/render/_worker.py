"""Single drawing per interpreter. All cache and working files live in a temporary folder."""

import hashlib
import json
import os
import sys
from pathlib import Path

from ..errors import PreviewError


def _render():
    try:
        from ._engine import render
        from .curves import Unsupported
    except PreviewError:
        raise
    except Exception as exc:
        raise PreviewError(
            "Cannot initialize the renderer or its fonts",
            code="renderer-init",
            details=(type(exc).__name__,),
        ) from exc
    try:
        review = "review.png" if "--dimension-review" in sys.argv[1:] else None
        meta = render("source.dwg", "image.png", detailed=False, review=review)
    except Unsupported as exc:
        reason = str(exc)[:100]
        raise PreviewError(
            f"Unsupported DWG geometry ({reason})",
            code="unsupported-geometry",
            details=(reason,),
        ) from exc
    result = {
        k: meta[k] for k in ("pixels", "alerts", "reject", "font_used", "font_changes", "output")
    }
    if review and not meta["reject"] and "review-small-dimension" in meta["alerts"]:
        result["review_sha256"] = hashlib.sha256(Path(review).read_bytes()).hexdigest()
    return result


def main():
    if os.getenv("DWG_DOCX_CHILD") != "1":
        raise RuntimeError("Not a rendering child")
    try:
        result = _render()
    except PreviewError as exc:
        result = dict(error=exc.code, message=str(exc), details=exc.details)
    except Exception as exc:
        # Avoid leaking temporary paths, source text, or version-dependent tracebacks.
        result = dict(
            error="renderer-failed", message="DWG rendering failed", details=[type(exc).__name__]
        )
    with Path("result.json").open("x", encoding="utf8") as f:
        json.dump(result, f)


if __name__ == "__main__":
    main()
