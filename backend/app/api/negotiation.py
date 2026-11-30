"""Content negotiation that always answers JSON, whatever ``Accept`` says.

The FastAPI backend ignored ``Accept`` and ``?format=``; DRF's default would
answer 406 or 404 for some values, so negotiation is switched off.
"""

from rest_framework.negotiation import BaseContentNegotiation


class JSONOnlyNegotiation(BaseContentNegotiation):
    """Pick the first (only) renderer; request bodies are parsed by the views."""

    def select_parser(self, request, parsers):
        """Return the first parser, if any (the API configures none)."""
        return parsers[0] if parsers else None

    def select_renderer(self, request, renderers, format_suffix=None):
        """Return the JSON renderer and its media type."""
        renderer = renderers[0]
        return renderer, renderer.media_type
