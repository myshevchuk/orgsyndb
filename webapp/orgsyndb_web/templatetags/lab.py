"""Template tags of the lab application's pages."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

from django import forms, template
from django.forms import BaseForm, BoundField
from django.utils.html import format_html
from django.utils.safestring import SafeString, mark_safe
from django.utils.translation import gettext as _

from orgsyndb_web.context_processors import active_language, site_strings

register = template.Library()


@register.simple_tag
def indent(depth: int) -> str:
    """Return the indent of a term's label at DEPTH in a choice."""
    from vocabulary.forms import INDENT
    return INDENT * depth


@register.simple_tag
def site_string(key: str) -> str:
    """Return the site's interface string KEY in the active language.

    Raises KeyError when the site has no string KEY."""
    return site_strings(active_language())[key]


def not_in_collection(text: str) -> SafeString:
    """Return TEXT followed by the mark of a name the collection
    lacks."""
    return format_html('{} <span class="lab-mark">({})</span>', text,
                       _("not in the collection"))


@register.simple_tag
def marked(text: str) -> SafeString:
    """Return TEXT as HTML, followed by the mark of a name the
    collection lacks."""
    return not_in_collection(text)


@register.simple_tag
def substance(found: Any) -> SafeString:
    """Return the substance FOUND as HTML: its name in the active
    language, linking to its page in the registry."""
    return format_html('<a href="/lab/registry/substances/{}/">{}</a>',
                       found.key, found.shown_name)


@register.simple_tag
def procedure(ident: str, known: bool) -> SafeString:
    """Return the procedure IDENT as HTML: a link to its page when KNOWN,
    else IDENT with the mark of a name the collection lacks."""
    if not known:
        return not_in_collection(ident)
    return format_html('<a href="/procedures/{}/">{}</a>', ident.lower(),
                       ident)


@register.simple_tag
def sequence(ident: str, known: bool) -> SafeString:
    """Return the sequence IDENT as HTML: a link to its page when KNOWN,
    else IDENT with the mark of a name the collection lacks."""
    if not known:
        return not_in_collection(ident)
    return format_html('<a href="/sequences/{}/">{}</a>', ident.lower(),
                       ident)


@register.simple_tag
def person(user: Any) -> SafeString:
    """Return USER's initials with the display name as title, or nothing
    for no user."""
    if user is None:
        return mark_safe("")
    return format_html('<abbr title="{}">{}</abbr>', user.display_name,
                       user.initials)


@register.filter
def yes_no(value: bool) -> str:
    """Return ``yes`` or ``no`` in the active language."""
    return _("yes") if value else _("no")


@register.simple_tag
def field_label(field: BoundField) -> SafeString:
    """Return the ``<label>`` of FIELD without a suffix, a required
    field's followed by the mark ``*``, which assistive technology skips
    (``aria-hidden``)."""
    tag = str(field.label_tag(label_suffix=""))
    if not field.field.required:
        return mark_safe(tag)
    return mark_safe(tag.removesuffix("</label>")
                     + ' <span aria-hidden="true" class="lab-required">'
                     "*</span></label>")


@register.simple_tag
def error_name(field: BoundField) -> str:
    """Return the name that the error summary gives FIELD: its
    ``aria-label``, such as ``Count 3`` for a row of a delivery note,
    or else its label."""
    return field.field.widget.attrs.get("aria-label") or field.label


@register.filter
def has_required(form: BaseForm) -> bool:
    """Tell whether FORM shows a required field, which carries the
    mark ``*``."""
    return any(field.field.required for field in form.visible_fields())


def _active_mode(form: BaseForm, driver: str) -> str:
    """Return the active value of DRIVER on FORM."""
    current = form[driver].value()
    if driver == "source" and not current:
        return "made"
    return str(current or "")


def _has_mode_switch(form: BaseForm) -> bool:
    """Tell whether FORM renders a visible mode switch section."""
    driver = getattr(form, "mode_field", "")
    return bool(driver and driver in form.fields
                and not form[driver].is_hidden)


@register.simple_tag
def form_controllers(form: BaseForm, preview_template: str = "") -> str:
    """Return the Stimulus controllers needed by FORM and its preview."""
    controllers = []
    if preview_template:
        controllers.append("booking-preview")
    if _has_mode_switch(form) or any(
            getattr(field.field, "show_when", None)
            for field in form.visible_fields()):
        controllers.append("conditional-fields")
    if getattr(form, "has_substance_filter", False):
        controllers.append("substance-filter")
    if getattr(form, "has_vessel_unit", False):
        controllers.append("vessel-unit")
    if getattr(form, "tracks_structure", False):
        controllers.append("structure-values")
    return " ".join(controllers)


@register.filter
def hidden_by_mode(field: BoundField, form: BaseForm) -> bool:
    """Tell whether FORM's driver hides FIELD."""
    condition = getattr(field.field, "show_when", None)
    if not condition:
        return False
    driver, expected = condition
    return _active_mode(form, driver) != expected


@register.filter
def is_suggested_number(field: BoundField) -> bool:
    """Tell whether FIELD displays a locked number suggestion."""
    attrs = field.field.widget.attrs
    return bool(attrs.get("readonly")) and attrs.get(
        "data-suggested-number-target") == "input"


@register.filter
def field_width_class(field: BoundField) -> str:
    """Return the width modifier CSS class for FIELD, or an empty string."""
    hint = getattr(field.field, "width_hint", "")
    if hint:
        return f"lab-field--{hint}"
    if is_suggested_number(field):
        return "lab-field--code"
    if isinstance(field.field, (forms.DecimalField, forms.IntegerField)):
        return "lab-field--number"
    if isinstance(field.field, forms.DateField):
        return "lab-field--date"
    if field.name in ("unit", "yield_unit"):
        return "lab-field--unit"
    return ""


@dataclass(frozen=True)
class FieldCell:
    """One rendered field slot, optionally paired with a unit field."""

    field: BoundField
    partner: BoundField | None = None


@dataclass(frozen=True)
class LayoutItem:
    """A single field cell or a horizontal row of cells."""

    kind: str
    cell: FieldCell | None = None
    cells: tuple[FieldCell, ...] = ()


@dataclass(frozen=True)
class ModeBranch:
    """One branch of a mode-switched section."""

    value: str
    active: bool
    items: tuple[LayoutItem, ...]


@dataclass(frozen=True)
class LayoutBlock:
    """Top-level layout block: plain fields, a mode section, or a section."""

    kind: str
    first: bool = False
    label: Any = ""
    items: tuple[LayoutItem, ...] = ()
    driver: str = ""
    field: BoundField | None = None
    branches: tuple[ModeBranch, ...] = ()


@dataclass(frozen=True)
class FormLayout:
    """Hidden fields and ordered layout blocks of a form."""

    hidden: tuple[BoundField, ...]
    blocks: tuple[LayoutBlock, ...]


def _cell(form: BaseForm, name: str, taken: set[str]) -> FieldCell:
    """Return NAME's cell with its visible unit partner, if any partner
    is not in TAKEN, and add both names to TAKEN."""
    taken.add(name)
    partner = unit_partner(form, name)
    if partner is None or partner.is_hidden or partner.name in taken:
        return FieldCell(form[name], None)
    taken.add(partner.name)
    return FieldCell(form[name], partner)


def _pack_items(form: BaseForm, names: Sequence[str]
                ) -> tuple[LayoutItem, ...]:
    """Group visible field NAMES into single cells and declared rows."""
    visible = [name for name in names
               if name in form.fields and not form[name].is_hidden]
    rows = [tuple(group) for group in getattr(form, "rows", ())]
    consumed: set[str] = set()
    items: list[LayoutItem] = []
    for index, name in enumerate(visible):
        if name in consumed:
            continue
        remaining = [n for n in visible[index:] if n not in consumed]
        matched = next(
            (present for present in (
                [n for n in group if n in remaining] for group in rows)
             if len(present) >= 2 and present[0] == name), [])
        if not matched:
            items.append(LayoutItem("field", cell=_cell(form, name,
                                                         consumed)))
            continue
        units = {partner.name for partner in (
            unit_partner(form, n) for n in matched) if partner is not None}
        matched = [n for n in matched if n not in units]
        consumed.update(matched)
        cells = []
        for cell_name in matched:
            consumed.discard(cell_name)
            cells.append(_cell(form, cell_name, consumed))
        items.append(LayoutItem("row", cells=tuple(cells))
                     if len(cells) > 1 else LayoutItem("field",
                                                       cell=cells[0]))
    return tuple(items)


@register.simple_tag
def form_layout(form: BaseForm) -> FormLayout:
    """Return the hidden fields and ordered layout blocks of FORM."""
    hidden = tuple(field for field in form if field.is_hidden)
    visible = [field.name for field in form if not field.is_hidden]
    has_mode = _has_mode_switch(form)
    sections = getattr(form, "sections", ())
    if not has_mode and not sections:
        items = _pack_items(form, visible)
        blocks = (LayoutBlock("plain", first=True, items=items),) if items \
            else ()
        return FormLayout(hidden=hidden, blocks=blocks)

    placed: set[str] = set()
    if has_mode:
        placed.add(form.mode_field)
        for _value, branch_names in getattr(form, "mode_branches", ()):
            placed.update(branch_names)
    for _label, section_names in sections:
        placed.update(section_names)

    blocks_list: list[LayoutBlock] = []
    leading = [name for name in visible if name not in placed]
    if leading:
        blocks_list.append(LayoutBlock("plain",
                                       items=_pack_items(form, leading)))
    if has_mode:
        driver = form.mode_field
        active = _active_mode(form, driver)
        branches = tuple(
            ModeBranch(value=value, active=(value == active),
                       items=_pack_items(form, branch_names))
            for value, branch_names in getattr(form, "mode_branches", ()))
        blocks_list.append(LayoutBlock(
            "mode", driver=driver, field=form[driver], branches=branches))
    for label, section_names in sections:
        items = _pack_items(form, section_names)
        if items:
            blocks_list.append(LayoutBlock("section", label=label,
                                           items=items))

    marked = tuple(replace(block, first=(index == 0))
                   for index, block in enumerate(blocks_list))
    return FormLayout(hidden=hidden, blocks=marked)


@register.simple_tag
def unit_partner(form: BaseForm, field_name: str) -> BoundField | None:
    """Return the bound unit field paired with FIELD_NAME on FORM, or
    None when FIELD_NAME has no active pair."""
    pairs = getattr(form, "unit_pairs", {})
    partner = pairs.get(field_name)
    if partner and partner in form.fields:
        return form[partner]
    return None
