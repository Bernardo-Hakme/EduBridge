"""Optional teacher-explanation placeholder with a deterministic fallback."""

from app.config import settings

FALLBACK_EXPLANATION = (
    "The profile shows which foundational skills may need more practice."
)


def teacher_explanation(profile_summary: str) -> str:
    """Return an optional plain-language summary or the offline fallback.

    Args:
        profile_summary: Short, non-identifying summary prepared by the caller.

    Returns:
        str: Fallback text when disabled; future provider output when enabled.

    Raises:
        NotImplementedError: If the optional provider integration is enabled.
    """
    del profile_summary
    if not settings.llm_enabled:
        return FALLBACK_EXPLANATION
    raise NotImplementedError("TODO(owner A): add optional teacher explanation only")
