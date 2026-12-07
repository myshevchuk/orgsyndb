"""Render procedure sections and report unresolved links to lab records."""

import re
from dataclasses import dataclass

from django.urls import reverse
from django.utils.safestring import SafeString, mark_safe
from markdown_it import MarkdownIt
from markdown_it.rules_inline import StateInline, image
from markdown_it.token import Token
from mdit_py_plugins.subscript import sub_plugin
from mdit_py_plugins.superscript import superscript_plugin

from collection.models import Procedure
from registry.models import Substance

RECORD = re.compile(r"(procedure|substance):([0-9]+)\Z")


def _image_text(state: StateInline, silent: bool) -> bool:
    """Parse an image and retain only its plain alternative text."""
    if not image(state, silent):
        return False
    if not silent:
        token = state.tokens[-1]
        token.type, token.tag, token.attrs = "text", "", {}
        token.content = state.md.renderer.renderInlineAsText(
            token.children or [], state.md.options, state.env)
        token.children = None
    return True


_parser = (MarkdownIt("commonmark", {"html": False})
           .enable("table").use(sub_plugin).use(superscript_plugin))
_parser.inline.ruler.at("image", _image_text)
_valid = _parser.validateLink
# Parse all link syntax so that disallowed targets can be rendered as text.
_parser.validateLink = lambda url: True


@dataclass(frozen=True)
class Rendered:
    html: SafeString
    missing: tuple[str, ...]


def render_section(text: str) -> Rendered:
    """Render TEXT and return its HTML and its missing record targets."""
    tokens = _parser.parse(text)
    missing = {}
    resolved: dict[str, tuple[str, str] | None] = {}
    for block in tokens:
        if not block.children:
            continue
        children = block.children
        output = []
        closing = None
        for index, token in enumerate(children):
            if token.type == "link_open":
                href = str(token.attrGet("href"))
                if match := RECORD.fullmatch(href):
                    if href not in resolved:
                        resolved[href] = _record_link(*match.groups())
                    link = resolved[href]
                    if link is None:
                        missing[href] = None
                        token = Token("span_open", "span", 1,
                                      attrs={"class": "link-missing"})
                        label = href
                        closing = Token("span_close", "span", -1)
                    else:
                        url, label = link
                        token.attrSet("href", url)
                        closing = Token("link_close", "a", -1)
                    output.append(token)
                    if children[index + 1].type == "link_close":
                        output.append(Token("text", "", 0, content=label))
                elif (_valid(href) and href.lower().startswith(
                        ("http://", "https://", "mailto:"))):
                    output.append(token)
                    closing = Token("link_close", "a", -1)
            elif token.type == "link_close":
                if closing is not None:
                    output.append(closing)
                    closing = None
            else:
                output.append(token)
        block.children = output
    return Rendered(mark_safe(_parser.renderer.render(
        tokens, _parser.options, {})), tuple(missing))


def _record_link(kind: str, pk: str) -> tuple[str, str] | None:
    if len(pk.lstrip("0")) > 19:
        return None
    ident = int(pk.lstrip("0") or "0")
    if ident >= 2**63:
        return None
    if kind == "procedure":
        record = Procedure.objects.filter(pk=ident).first()
        if record:
            return record.get_absolute_url(), record.key
    else:
        substance = Substance.objects.filter(pk=ident).first()
        if substance:
            return (reverse("substance", args=[substance.key]),
                    substance.shown_name)
    return None
