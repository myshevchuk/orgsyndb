"""Structural assertions for the shared sidebar."""

from unittest import TestCase
from urllib.parse import urlsplit

from django.http import HttpResponse

from orgsyndb_web.context_processors import GROUPS, Link

from . import Element, page

NAV_LABEL = {"de": "Website", "en": "Site"}
SIDEBAR_TOGGLE = {"de": "Menü", "en": "Menu"}


def links() -> list[Link]:
    return [link for _, group in GROUPS for link in group]


def sections(path: str) -> list[Link]:
    """The links whose own URLs or section prefixes cover PATH."""
    return [
        link for link in links()
        if path == link.url or path.startswith(
            (link.url,) if link.sections is None else link.sections)
    ]


def nav(root: Element) -> Element:
    """The single navigation of the page's header."""
    header = root.find("header", cls="site-header")
    assert header is not None, "no site header"
    navs = header.find_all("nav")
    assert len(navs) == 1, f"{len(navs)} nav elements in the header"
    return navs[0]


def _elements(node: Element) -> list[Element]:
    return [child for child in node.children if isinstance(child, Element)]


def shown(root: Element) -> list[tuple[str, list[str]]]:
    """The rendered groups, each a label followed by a list of links."""
    lists = _elements(nav(root))
    assert [node.tag for node in lists] == ["ul"]
    groups = []
    for group in _elements(lists[0]):
        assert group.tag == "li"
        parts = _elements(group)
        assert len(parts) == 2 and parts[1].tag == "ul"
        label = parts[0]
        assert label.text() and not label.find_all("a") and label.tag != "a"
        hrefs = []
        for item in _elements(parts[1]):
            children = _elements(item)
            assert item.tag == "li" and [c.tag for c in children] == ["a"]
            href = children[0].get("href")
            assert href and children[0].text()
            hrefs.append(href)
        assert hrefs, "the group has no links"
        groups.append((label.text(), hrefs))
    assert groups, "the navigation has no groups"
    return groups


def marks(root: Element) -> list[tuple[str | None, str]]:
    """Each rendered link carrying aria-current, including duplicates."""
    return [(a.get("href"), a.attrs["aria-current"])
            for a in nav(root).find_all("a") if "aria-current" in a.attrs]


def assert_current(case: TestCase, response: HttpResponse, path: str) -> None:
    """Check unique membership before checking the rendered current link."""
    path = urlsplit(path).path
    case.assertEqual(response.status_code, 200, path)
    matching = sections(path)
    case.assertEqual(len(matching), 1,
                     f"{path} belongs to {[link.url for link in matching]}")
    url = matching[0].url
    case.assertEqual(marks(page(response)),
                     [(url, "page" if url == path else "true")])
