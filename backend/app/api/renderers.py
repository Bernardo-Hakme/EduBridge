"""JSON rendering identical to the FastAPI backend's ``JSONResponse``.

Compact separators, UTF-8 without ``\\u`` escapes, no NaN/Infinity, and no
special handling of U+2028/U+2029 (DRF's own renderer escapes those).
"""

import json
from typing import Any

from rest_framework.renderers import BaseRenderer


def dump_json(data: Any) -> bytes:
    """Serialize ``data`` exactly like Starlette's ``JSONResponse.render``."""
    return json.dumps(
        data, ensure_ascii=False, allow_nan=False, indent=None, separators=(",", ":")
    ).encode("utf-8")


class CompactJSONRenderer(BaseRenderer):
    """The only renderer: ``application/json`` without a charset parameter."""

    media_type = "application/json"
    format = "json"
    charset = None

    def render(self, data: Any, accepted_media_type=None, renderer_context=None):
        """Return the JSON bytes, or an empty body for ``None`` (204)."""
        if data is None:
            return b""
        return dump_json(data)
