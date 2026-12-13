"""The answers of the lab's forms, as a dialog and as a page.

A form view answers a request for the lab's dialog with the form alone
and a save with ``204 No Content`` and the event ``lab-saved``; any
other request gets the complete page and, after a save, a redirect.
"""

from collections.abc import Callable
from functools import wraps
from typing import Any
from unicodedata import category
from urllib.parse import urlsplit

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ValidationError
from django.db.models import Model
from django.forms import BaseForm, HiddenInput, ModelChoiceField
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.vary import vary_on_headers
from django_htmx.http import HttpResponseClientRedirect, trigger_client_event

FORM_TEMPLATE = "orgsyndb_web/form.html"

# The records a main list selects after a save that created one, by
# the model's name: the kind the list names and the attribute of the
# record that its ``selected`` parameter takes.
SELECTION: dict[str, tuple[str, str]] = {
    "article": ("article", "pk"),
    "item": ("item", "pk"),
    "batch": ("batch", "pk"),
    "vessel": ("vessel", "pk"),
    "deliverynote": ("note", "pk"),
    "order": ("order", "number"),
    "substance": ("substance", "pk"),
}


def for_dialog(request: HttpRequest) -> bool:
    """Tell whether REQUEST asks for a form to show in the lab's dialog."""
    return bool(request.htmx)


def is_subdialog(request: HttpRequest) -> bool:
    """Tell whether REQUEST targets the lab's nested form dialog."""
    return (for_dialog(request)
            and (request.htmx.target or "").partition("#")[1:]
            == ("#", "lab-subdialog-body"))


def dialog_auto_id(request: HttpRequest) -> str:
    """Return the field ID pattern for the form responding to REQUEST."""
    return "id_sub_%s" if is_subdialog(request) else "id_%s"


def fixes_choices(request: HttpRequest) -> bool:
    """Tell whether REQUEST's query asks to fix the choices it fills in."""
    return request.GET.get("fixed") == "1"


def fix_choice(form: BaseForm, name: str, value: str) -> Any:
    """Fix FORM's choice NAME to the record VALUE names, and return it.

    The fixed choice renders as a disabled hidden field holding the
    record's canonical value, with no sub-dialog link, and the form
    cleans that value whatever is posted for NAME. Return None, changing
    nothing, when VALUE names no record the choice offers.
    """
    field = form.fields[name]
    try:
        record = field.clean(value)
    except ValidationError:
        return None
    if record in field.empty_values:
        return None
    field.widget = HiddenInput()
    field.disabled = True
    form.initial[name] = (field.prepare_value(record)
                          if isinstance(field, ModelChoiceField)
                          else getattr(record, "pk", record))
    # A bound field read before keeps the initial value it read.
    form._bound_fields_cache.pop(name, None)
    return record


def safe_next(request: HttpRequest) -> str | None:
    """Return REQUEST's local ``next`` path, or None without a safe one.

    The query takes precedence over the posted value.
    """
    candidate = request.GET.get("next") or request.POST.get("next", "")
    if (candidate.startswith("/")
            and not candidate.startswith(("//", "/\\"))
            and all(category(char) != "Cc" for char in candidate)
            and url_has_allowed_host_and_scheme(
                candidate, {request.get_host()}, request.is_secure())):
        return candidate
    return None


def sign_in_next(request: HttpRequest) -> str:
    """Return the address to which signing in leads back after REQUEST.

    That is the path and query of the page that made the htmx request
    REQUEST, named by its ``HX-Current-URL`` header, when the page is on
    the host of REQUEST; otherwise the path of REQUEST.
    """
    current = request.htmx.current_url or ""
    if current and url_has_allowed_host_and_scheme(
            current, {request.get_host()}, request.is_secure()):
        parts = urlsplit(current)
        return (parts.path or "/") + (f"?{parts.query}" if parts.query
                                      else "")
    return request.path


def form_view(view: Callable[..., HttpResponse]
              ) -> Callable[..., HttpResponse]:
    """Decorate the form VIEW to need a signed-in user and to answer a
    request for a dialog (see ``for_dialog``).

    A request without a signed-in user is redirected to the sign-in page
    with ``next`` the path of the request. Where the request is for a
    dialog, a POST or a sub-dialog request answers ``401 Unauthorized``
    with an empty body so the open dialog keeps its input; any other
    dialog GET answers ``204 No Content`` with ``HX-Redirect`` to the
    sign-in page, whose ``next`` is the address of the page that made
    the request (see ``sign_in_next``). Every answer varies with the
    headers ``HX-Request`` and ``HX-Target``.
    """
    signed_in = login_required(view)

    @wraps(view)
    @vary_on_headers("HX-Request", "HX-Target")
    def wrapper(request: HttpRequest, *args: Any, **kwargs: Any
                ) -> HttpResponse:
        if for_dialog(request) and not request.user.is_authenticated:
            if request.method == "POST" or is_subdialog(request):
                return HttpResponse(status=401)
            return HttpResponseClientRedirect(
                redirect_to_login(sign_in_next(request)).url, status=204)
        return signed_in(request, *args, **kwargs)

    return wrapper


def show_refusal(form: BaseForm, refused: ValidationError,
                 rows: list[int] | None = None) -> None:
    """Add the errors of REFUSED to FORM, each at the field it names.

    For a refusal that concerns a line of a delivery note, that is one
    whose ``line`` attribute is not None, ROWS maps the line's position
    to the row of the form that holds it, and the error goes to that
    row's field, such as ``count_3``. An error at a name the form lacks
    goes to the form as a whole.
    """
    if not hasattr(refused, "error_dict"):
        form.add_error(None, refused.messages)
        return
    line = getattr(refused, "line", None)
    for name, errors in refused.error_dict.items():
        if line is not None and rows is not None:
            name = f"{name}_{rows[line]}"
        form.add_error(name if name in form.fields else None,
                       [message for error in errors
                        for message in error.messages])


def render_form(request: HttpRequest, form: BaseForm,
                context: dict[str, Any],
                template: str = FORM_TEMPLATE) -> HttpResponse:
    """Render TEMPLATE with FORM and CONTEXT.

    When REQUEST is for a dialog (see ``for_dialog``), only the template's
    partial ``form`` is rendered, to post from the dialog; otherwise the
    complete page is.
    """
    if for_dialog(request):
        dialog_id = "lab-subdialog" if is_subdialog(request) else "lab-dialog"
        return render(request, f"{template}#form", {
            "form": form, "dialog": True, "dialog_id": dialog_id, **context,
        })
    return render(request, template, {"form": form, **context})


def form_page(request: HttpRequest, form: BaseForm,
              book: Callable[[dict[str, Any]], HttpResponse],
              context: dict[str, Any],
              template: str = FORM_TEMPLATE) -> HttpResponse:
    """Show FORM, or pass the cleaned data of the posted FORM to BOOK and
    return its response.

    A form with errors, and one whose booking is refused by raising a
    ``ValidationError``, shows again with the errors at their fields.
    CONTEXT goes to TEMPLATE beside the form (see ``render_form``).
    """
    if request.method == "POST" and form.is_valid():
        try:
            return book(form.cleaned_data)
        except ValidationError as refused:
            show_refusal(form, refused, form.cleaned_data.get("rows"))
    return render_form(request, form, context, template)


def _saved_detail(record: Model | None = None, created: bool = False,
                  *, again: bool = False,
                  extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Return the detail for ``lab-saved``, including any EXTRA fields."""
    detail: dict[str, Any] = {}
    if record is not None:
        name = record._meta.model_name
        detail[name] = str(record.pk) if name == "substance" else record.pk
        if created and name in SELECTION:
            kind, attribute = SELECTION[name]
            value = getattr(record, attribute)
            if kind in {"article", "substance"}:
                value = str(value)
            detail["select"] = {"kind": kind, "value": value}
    if again:
        detail["again"] = True
    if extra is not None:
        detail.update(extra)
    return detail


def finish(request: HttpRequest, target: str, record: Model | None = None,
           created: bool = False, *,
           extra: dict[str, Any] | None = None) -> HttpResponse:
    """Answer a form that was saved, without leaving a message.

    A request for a dialog (see ``for_dialog``) gets ``204 No Content``
    with an ``HX-Trigger`` header that fires the event ``lab-saved``.
    Its detail names RECORD's ID, when given, under the record's model
    name, such as ``item``. When CREATED is true and the record's kind
    has a main list, the detail also holds ``select``, the kind and the
    value the list's ``selected`` parameter takes for the record (see
    ``SELECTION``). The detail also includes any EXTRA fields. Any other
    request is redirected to TARGET.
    """
    if not for_dialog(request):
        return redirect(target)
    return trigger_client_event(
        HttpResponse(status=204), "lab-saved",
        _saved_detail(record, created, extra=extra))


def saved(request: HttpRequest, text: str, target: str,
          record: Model | None = None, created: bool = False, *,
          extra: dict[str, Any] | None = None,
          ) -> HttpResponse:
    """Answer the saved form (see ``finish``).

    Leave the message TEXT for a page or a top-level dialog.
    """
    if not is_subdialog(request):
        messages.success(request, text)
    return finish(request, target, record, created, extra=extra)


def saved_again(request: HttpRequest, text: str,
                fresh: Callable[[], HttpResponse],
                record: Model | None = None, created: bool = False
                ) -> HttpResponse:
    """Leave the message TEXT and answer a save that starts the form
    again.

    A request for a dialog (see ``for_dialog``) gets the response from
    FRESH with an ``HX-Trigger`` header firing ``lab-saved``, whose
    detail holds ``again: True`` beside what ``finish`` builds for
    RECORD and CREATED. Any other request redirects to ``request.path``
    without its query.
    """
    messages.success(request, text)
    if not for_dialog(request):
        return redirect(request.path)
    return trigger_client_event(
        fresh(), "lab-saved",
        _saved_detail(record, created, again=True))
