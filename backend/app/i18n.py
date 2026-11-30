"""Language negotiation and translated text lookup.

Rules:
    * ``?lang=`` wins. An unsupported value is rejected with 400
      ``unsupported_language``.
    * Otherwise the first supported language in ``Accept-Language`` (by q
      value) is used. Browsers send many languages, so unsupported ones there
      are skipped, not rejected.
    * Otherwise the caller's fallback (a session's or student's language),
      then ``DEFAULT_LANG``, then ``en``.
    * Missing texts fall back to English and are labelled ``source``.
"""

from collections.abc import Mapping
from typing import Any

from app.config import settings
from app.content.loader import get_content
from app.errors import ApiError


def supported_languages() -> tuple[str, ...]:
    """Return the languages the content can be served in."""
    return get_content().languages


def check_language(lang: str) -> str:
    """Return the normalized language code or raise 400 if unsupported."""
    code = lang.strip().lower().replace("_", "-").split("-")[0]
    if code not in supported_languages():
        raise ApiError(
            400,
            "unsupported_language",
            f"Language {lang!r} is not supported; use one of "
            f"{', '.join(supported_languages())}",
        )
    return code


def check_region(region: str | None) -> str | None:
    """Return an uppercase ISO 3166-1 alpha-2 code, or raise 400 ``invalid_region``.

    The region is the country where a cohort is taught, never a learner's
    origin.
    """
    if region is None or region.strip() == "":
        return None
    code = region.strip().upper()
    if len(code) != 2 or not code.isascii() or not code.isalpha():
        raise ApiError(
            400,
            "invalid_region",
            f"Region {region!r} must be a two-letter country code such as DE",
        )
    return code


def _from_accept_language(header: str) -> str | None:
    """Return the best supported language from an Accept-Language header."""
    candidates: list[tuple[float, int, str]] = []
    for index, part in enumerate(header.split(",")):
        pieces = part.strip().split(";")
        tag = pieces[0].strip().lower().split("-")[0]
        quality = 1.0
        for param in pieces[1:]:
            name, _, value = param.strip().partition("=")
            if name == "q":
                try:
                    quality = float(value)
                except ValueError:
                    quality = 0.0
        if tag and quality > 0:
            candidates.append((-quality, index, tag))
    for _, _, tag in sorted(candidates):
        if tag in supported_languages():
            return tag
    return None


class RequestLanguage:
    """The language a request explicitly asked for.

    ``value`` is ``None`` when neither ``?lang=`` nor a usable
    ``Accept-Language`` was sent; use :meth:`or_default`.

    Raises:
        ApiError: 400 ``unsupported_language`` for an unsupported ``?lang=``.
    """

    def __init__(
        self, lang: str | None = None, accept_language: str | None = None
    ) -> None:
        if lang:
            self.value: str | None = check_language(lang)
        elif accept_language:
            self.value = _from_accept_language(accept_language)
        else:
            self.value = None

    @classmethod
    def from_request(cls, request: Any) -> "RequestLanguage":
        """Read ``?lang=`` (last value wins) and ``Accept-Language``."""
        return cls(request.GET.get("lang"), request.headers.get("Accept-Language"))

    def or_default(self, fallback: str | None = None) -> str:
        """Return the requested language, else ``fallback``, else the default."""
        for candidate in (self.value, fallback, settings.default_lang, "en"):
            if candidate and candidate in supported_languages():
                return candidate
        return "en"


def pick(
    texts: Mapping[str, str], lang: str, review: Mapping[str, str]
) -> tuple[str, str, str]:
    """Return ``(text, language used, translation label)`` for ``lang``.

    The label is ``source`` for English, otherwise the stored review state
    (``machine`` unless a person marked it ``reviewed``).
    """
    if lang != "en" and texts.get(lang):
        return texts[lang], lang, review.get(lang, "machine")
    return texts["en"], "en", "source"
