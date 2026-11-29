"""The article number suggested for an article that has none."""

import re
from collections.abc import Iterable

NUMBERED = re.compile(r"\A([A-Za-z]+)-(\d+)\Z")


def next_number(numbers: Iterable[str]) -> str | None:
    """Return the article number that follows the highest of NUMBERS
    made of letters, a hyphen and digits: its prefix and its number
    increased by one, written in at least as many digits, such as
    ``CH-0031`` after ``CH-0030``. Of two with the same number, the one
    whose prefix sorts last counts. Return None when no number has that
    form."""
    found = [(int(match[2]), match[1], len(match[2]))
             for match in map(NUMBERED.match, numbers) if match]
    if not found:
        return None
    number, prefix, width = max(found)
    return f"{prefix}-{number + 1:0{width}d}"
