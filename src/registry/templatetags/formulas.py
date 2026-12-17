"""Template filters for rendering chemical formulas."""

import re

from django import template
from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

register = template.Library()

_SUBSCRIPT_RE = re.compile(r"(?<=[A-Za-z)\]])(\d+)")


@register.filter
def formula_html(value: str | None) -> SafeString:
    """Format VALUE as HTML with stoichiometric counts in ``<sub>`` tags.

    Escape VALUE for HTML and wrap each run of ASCII digits that directly
    follows an ASCII letter or closing bracket (``)`` or ``]``) in ``<sub>``.
    Leading coefficients such as ``2`` in ``2H2O`` remain plain text. Return
    an empty safe string when VALUE is None or empty.
    """
    if not value:
        return mark_safe("")
    text = str(value)
    parts: list[str] = []
    pos = 0
    for match in _SUBSCRIPT_RE.finditer(text):
        parts.append(escape(text[pos:match.start()]))
        parts.append(f"<sub>{match.group(1)}</sub>")
        pos = match.end()
    parts.append(escape(text[pos:]))
    return mark_safe("".join(parts))
