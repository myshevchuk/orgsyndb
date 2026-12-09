"""Number suggestions and matching for articles, notes and batches."""

from collections.abc import Iterable
from typing import Any

from django.core.exceptions import ValidationError

from inventory.models import Article, Batch, DeliveryNote, Source
from orgsyndb_web.lab_settings import (INITIALS, get_setting,
                                      parse_number_format)

NUMBER_MAX_LENGTH = 30


def _number_parts(
    template: str, initials: str, allow_initials: bool, max_length: int,
) -> tuple[str, int, str] | None:
    """Return the resolved prefix, counter width and suffix, if available."""
    try:
        prefix, width, suffix = parse_number_format(
            template, allow_initials=allow_initials, max_length=max_length)
    except ValidationError:
        return None

    if INITIALS in template:
        initials = initials.strip()
        if not initials:
            return None
        prefix = prefix.replace(INITIALS, initials)
        suffix = suffix.replace(INITIALS, initials)
    return prefix, width, suffix


def _counter_digits(value: str, prefix: str, suffix: str) -> str:
    """Return the ASCII digits between PREFIX and SUFFIX, or empty."""
    if not (value.startswith(prefix) and value.endswith(suffix)):
        return ""
    digits = value[len(prefix):len(value) - len(suffix)]
    return digits if digits.isascii() and digits.isdigit() else ""


def matches_number_format(
    template: str, value: str, *, initials: str = "",
    allow_initials: bool = False,
) -> bool:
    """Tell whether VALUE has TEMPLATE's exact affixes around ASCII digits.

    ALLOW_INITIALS permits substitution of stripped INITIALS. An invalid
    template or missing required initials yields False.
    """
    parts = _number_parts(template, initials, allow_initials,
                          NUMBER_MAX_LENGTH)
    if parts is None:
        return False
    prefix, _, suffix = parts
    return bool(_counter_digits(value, prefix, suffix))


def format_example(
    template: str, *, initials: str = "", allow_initials: bool = False,
) -> str | None:
    """Return TEMPLATE's first number with INITIALS when permitted.

    Return None if the format cannot produce a number within the length
    limit, including when required initials are blank.
    """
    return next_in_format(template, (), initials=initials,
                          allow_initials=allow_initials)


def next_in_format(
    template: str, existing: Iterable[str | None], *, initials: str = "",
    allow_initials: bool = False, max_length: int = NUMBER_MAX_LENGTH,
) -> str | None:
    """Return the next number for TEMPLATE following the matching EXISTING.

    Match prefixes and suffixes case-insensitively and use at least the
    widest matching counter. Start at one when nothing matches. Return
    None if the format is invalid, required INITIALS are blank, or the
    result exceeds MAX_LENGTH.
    """
    parts = _number_parts(template, initials, allow_initials, max_length)
    if parts is None:
        return None
    prefix, width, suffix = parts
    max_width = max_length - len(prefix) - len(suffix)
    if width > max_width:
        return None

    start, end = prefix.casefold(), suffix.casefold()
    highest = 0
    for number in existing:
        if not number:
            continue
        digits = _counter_digits(number.casefold(), start, end)
        if digits:
            if len(digits) > max_width:
                return None
            highest = max(highest, int(digits))
            width = max(width, len(digits))

    result = f"{prefix}{highest + 1:0{width}d}{suffix}"
    return result if len(result) <= max_length else None


def next_article_number() -> str | None:
    """Return the next article number in the configured format, if any."""
    numbers = Article.objects.exclude(article_number__isnull=True).exclude(
        article_number="").values_list("article_number", flat=True)
    return next_in_format(get_setting("article_number_format"), numbers)


def next_note_number() -> str | None:
    """Return the next note number in the configured format, if any."""
    numbers = DeliveryNote.objects.exclude(number__isnull=True).exclude(
        number="").values_list("number", flat=True)
    return next_in_format(get_setting("delivery_note_number_format"), numbers)


def next_batch_number(user: Any) -> str | None:
    """Return the next made batch number, if any, using USER's initials."""
    numbers = Batch.objects.filter(source=Source.MADE).exclude(
        number="").values_list("number", flat=True)
    return next_in_format(get_setting("batch_number_format", user=user),
                          numbers,
                          initials=getattr(user, "initials", ""),
                          allow_initials=True)
