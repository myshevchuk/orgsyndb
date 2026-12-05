"""Template tags of the lab application's pages."""

from typing import Any

from django import template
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


@register.simple_tag
def form_controllers(form: BaseForm, preview_template: str = "") -> str:
    """Return the Stimulus controllers needed by FORM and its preview."""
    controllers = []
    if preview_template:
        controllers.append("booking-preview")
    if any(getattr(field.field, "show_when", None)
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
    """Tell whether FORM's driver hides FIELD, keeping errors visible."""
    condition = getattr(field.field, "show_when", None)
    if not condition or field.errors:
        return False
    driver, expected = condition
    current = form[driver].value()
    if driver == "source" and not current:
        current = "made"
    return str(current) != expected


@register.filter
def is_suggested_number(field: BoundField) -> bool:
    """Tell whether FIELD displays a locked number suggestion."""
    attrs = field.field.widget.attrs
    return bool(attrs.get("readonly")) and attrs.get(
        "data-suggested-number-target") == "input"


@register.simple_tag
def unit_partner(form: BaseForm, field_name: str) -> BoundField | None:
    """Return the bound unit field paired with FIELD_NAME on FORM, or
    None when FIELD_NAME has no active pair."""
    pairs = getattr(form, "unit_pairs", {})
    partner = pairs.get(field_name)
    if partner and partner in form.fields:
        return form[partner]
    return None


@register.filter
def is_paired_unit(form: BaseForm, field_name: str) -> bool:
    """Tell whether FIELD_NAME is the unit half of an active
    amount+unit pair on FORM."""
    pairs = getattr(form, "unit_pairs", {})
    return any(amount in form.fields and unit == field_name
               for amount, unit in pairs.items())
