"""The lab's procedure and sequence pages and forms."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from decimal import Decimal, ROUND_HALF_UP
from functools import wraps
from typing import Any
from urllib.parse import urlsplit

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Exists, Max, OuterRef, Prefetch, QuerySet
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import formats, timezone
from django.utils.translation import (gettext as _, gettext_lazy, ngettext,
                                      pgettext)
from django.views.decorators.http import require_POST, require_safe
from django_htmx.http import HttpResponseClientRedirect

from collection import markdown
from collection.forms import (
    DETAILS, AuthorsForm, ClassificationForm, DetailsForm, NewProcedureForm,
    ReagentsForm, ScopeForm, SectionForm, SequenceForm, StepsForm,
    section_field,
)
from collection.history import history_for
from collection.models import (
    JOURNAL_ENTRY_ONCE, JOURNAL_ENTRY_TAKEN, SECTIONS, EntrySubstance,
    Procedure, ProcedureRevision, Reagent, RevisionAuthor, Role, ScopeEntry,
    Sequence, Status, Step, intermediates, lock_entry_procedures,
)
from inventory.models import Batch
from orgsyndb_web import dialogs
from orgsyndb_web.lists import amount_data_sort
from tasks.models import Counter, Order, Stage, Task, TaskKind

ROWS = "collection/rows_form.html"
STALE = gettext_lazy(
    "The draft has been changed or checked meanwhile; please open it again.")
AUTHOR = gettext_lazy("Only someone who is not an author can check.")
WITHDRAWN = gettext_lazy("The procedure is withdrawn.")
ENTRY_IN_USE = gettext_lazy(
    "An order or sequence uses this entry; withdraw it and add a new one.")


def write_view(view: Callable[..., HttpResponse]
               ) -> Callable[..., HttpResponse]:
    """Require sign-in and run each POST in a single transaction."""
    @dialogs.form_view
    @wraps(view)
    def wrapped(request: HttpRequest, *args: Any,
                **kwargs: Any) -> HttpResponse:
        if request.method == "POST":
            with transaction.atomic():
                return view(request, *args, **kwargs)
        return view(request, *args, **kwargs)
    return wrapped


def _save(record: Any, request: HttpRequest,
          fields: dict[str, Any] | None = None) -> None:
    for name, value in (fields or {}).items():
        setattr(record, name, value)
    record._history_user = request.user
    record.save()


def _remove(rows: Any, request: HttpRequest) -> None:
    for row in rows:
        row._history_user = request.user
        row.delete()


def _form(request: HttpRequest, form: forms.Form, title: str, cancel: str,
          save: Callable[[dict[str, Any]], HttpResponse], *,
          template: str = dialogs.FORM_TEMPLATE,
          **context: Any) -> HttpResponse:
    return dialogs.form_page(request, form, save, {
        "title": title, "cancel": cancel, **context,
    }, template)


def _go(request: HttpRequest, target: str) -> HttpResponse:
    """Redirect to TARGET, including when a dialog submitted the form."""
    if dialogs.for_dialog(request):
        return HttpResponseClientRedirect(target, status=204)
    return redirect(target)


@contextmanager
def _procedure_write() -> Iterator[None]:
    """Roll back a procedure write and report a journal entry clash."""
    try:
        with transaction.atomic():
            yield
    except IntegrityError as error:
        diag = getattr(error.__cause__, "diag", None)
        if getattr(diag, "constraint_name", None) != JOURNAL_ENTRY_ONCE:
            raise
        raise ValidationError(
            {"journal_entry": JOURNAL_ENTRY_TAKEN}) from error


def _next_key(model: type[Procedure] | type[Sequence], prefix: str) -> str:
    """Issue MODEL's next key under its counter lock until transaction end."""
    counter, _created = Counter.objects.select_for_update().get_or_create(
        name=model._meta.model_name)
    key = model.objects.aggregate(last=Max("key"))["last"]
    number = int(key.removeprefix(prefix)) + 1 if key else 1
    if number > 9999:
        raise ValidationError(_("No more IDs are available."))
    counter.value = number
    counter.save(update_fields=["value"])
    return f"{prefix}{number:04d}"


def _object(request: HttpRequest, model: type[Procedure] | type[Sequence],
            key: str) -> Any:
    """Return MODEL by KEY, locking its row for a POST."""
    records = model.objects.all()
    if request.method == "POST":
        records = records.select_for_update()
    return get_object_or_404(records, key=key)


def _revision(procedure: Procedure, number: int) -> ProcedureRevision:
    return get_object_or_404(procedure.revisions, number=number)


def _draft_url(procedure: Procedure) -> str:
    return reverse("collection:draft", args=[procedure.key])


def _shown_draft_url(procedure: Procedure) -> str:
    shown = procedure.shown_revision
    return _draft_url(procedure) if shown and shown.checked else (
        procedure.get_absolute_url())


CHECK_FORM = "collection/check_form.html"


def _matches(request: HttpRequest, revision: ProcedureRevision) -> bool:
    return (not revision.checked
            and request.POST.get("seen") == revision.edited_at.isoformat())


def _list_return(request: HttpRequest) -> str | None:
    """Return the posted ``next`` URL when it is a local procedure list."""
    candidate = dialogs.safe_next(request)
    if candidate and urlsplit(candidate).path == reverse(
            "collection:catalogue"):
        return candidate
    return None


def _format_yield(value: Decimal) -> str:
    """Format a yield percentage without trailing fractional zeros."""
    number = Decimal(str(value)).normalize()
    if number == number.to_integral():
        number = number.quantize(Decimal("1"))
    return formats.number_format(number)


def _lab_work(procedure: Procedure) -> dict[str, Any]:
    """Return connected notebooks, stages and batches for PROCEDURE."""
    runs = Task.objects.filter(kind=TaskKind.RUN).select_related(
        "journal_entry__notebook"
    ).prefetch_related(
        Prefetch("batches", queryset=Batch.objects.select_related(
            "substance").order_by("-pk"))
    )
    stages = list(
        Stage.objects.filter(entry__procedure=procedure)
        .select_related("order", "entry__procedure")
        .prefetch_related(Prefetch("tasks", queryset=runs, to_attr="runs"))
        .order_by("-order_id", "position")
    )
    notebooks_by_pk = {}
    if procedure.journal_entry_id is not None:
        notebooks_by_pk[procedure.journal_entry_id] = procedure.journal_entry
    batches_by_pk = {}
    for stage in stages:
        for run in stage.runs:
            if run.journal_entry_id is not None:
                notebooks_by_pk[run.journal_entry_id] = run.journal_entry
            for batch in run.batches.all():
                batches_by_pk[batch.pk] = batch
    notebooks = sorted(
        notebooks_by_pk.values(),
        key=lambda entry: (entry.notebook.code, entry.number),
    )
    batches = sorted(batches_by_pk.values(), key=lambda batch: batch.pk,
                     reverse=True)
    active_tab = (
        "notebooks" if notebooks else
        "tasks" if stages else
        "batches" if batches else
        "notebooks"
    )
    return {
        "notebooks": notebooks, "stages": stages, "batches": batches,
        "active_tab": active_tab,
    }


def _sequence_yields(
    sequence: Sequence, steps: list[Step],
) -> tuple[list[dict[str, Any]], str | None]:
    """Return step display rows and the formatted overall yield, or None."""
    mids = intermediates([step.entry for step in steps])
    rows = []
    values: list[float] = []
    complete = bool(steps)
    for index, step in enumerate(steps):
        if index < len(steps) - 1:
            wanted = mids[index].pk if mids[index] is not None else None
        else:
            wanted = sequence.target_id
        product = next(
            (row for row in step.entry.products if row.substance_id == wanted),
            None,
        )
        yield_val = product.yield_percent if product is not None else None
        if yield_val is None:
            complete = False
            yield_text = "–"
        else:
            values.append(yield_val)
            yield_text = f"{_format_yield(yield_val)} %"
        rows.append({"step": step, "yield_text": yield_text})
    if not complete:
        return rows, None
    ratio = Decimal(1)
    for val in values:
        ratio *= Decimal(str(val)) / Decimal(100)
    overall = int((ratio * Decimal(100)).quantize(
        Decimal("1"), rounding=ROUND_HALF_UP))
    factors = " × ".join(f"{_format_yield(val)} %" for val in values)
    return rows, f"{overall} % ({factors})"


def _reagent_table(revision: ProcedureRevision) -> list[dict[str, Any]]:
    """Return the reagent rows and their displayed quantities."""
    rows = [(row, row.mmol)
            for row in revision.reagents.select_related("substance")]
    reference = next((mmol for _, mmol in rows if mmol is not None), None)
    figures = []
    for row, mmol in rows:
        amount = (f"{formats.number_format(row.amount.normalize())} {row.unit}"
                  if row.amount is not None else "")
        if mmol is None:
            shown_mmol = equivalents = "–"
        else:
            rounded = Decimal(format(mmol, ".3g"))
            shown_mmol = formats.number_format(rounded)
            ratio = format(mmol / reference, ".2f")
            ratio = ratio[:-1] if ratio.endswith("0") else ratio
            equivalents = formats.number_format(Decimal(ratio))
        figures.append({
            "row": row, "amount": ", ".join(filter(None, (amount, row.note))),
            "amount_key": amount_data_sort(row.amount, row.unit),
            "mmol": shown_mmol, "equivalents": equivalents,
        })
    return figures


def active_entries() -> QuerySet[ScopeEntry]:
    """Return current scope entries with their substances prefetched."""
    return ScopeEntry.objects.filter(withdrawn=False).annotate(
        _in_use=(
            Exists(Step.objects.filter(entry_id=OuterRef("pk")))
            | Exists(Stage.objects.filter(entry_id=OuterRef("pk")))
        ),
    ).prefetch_related(
        Prefetch("substances", queryset=EntrySubstance.objects.select_related(
            "substance")))


def procedure_widgets(
    procedure: Procedure, revision: ProcedureRevision,
    entries: list[ScopeEntry], active: bool = False,
) -> dict[str, Any]:
    """Return the scope, reagent and classification widgets' context.

    ACTIVE includes entry editing permissions for the procedure page.
    """
    return {
        "procedure": procedure, "revision": revision,
        "authors": list(revision.authors.select_related("user")),
        "entries": [
            (entry, active and not (
                entry._in_use if hasattr(entry, "_in_use")
                else entry.in_use))
            for entry in entries
        ],
        "can_add_entry": active and (procedure.general or not entries),
        "reagents": _reagent_table(revision),
    }


@require_safe
def procedure_page(request: HttpRequest, key: str, mode: str = "shown",
                   number: int | None = None) -> HttpResponse:
    """Render the requested revision or raise 404 if it does not exist."""
    procedure = get_object_or_404(
        Procedure.objects.select_related(
            "reaction_type", "project", "journal_entry__notebook"
        ).prefetch_related(Prefetch("revisions", queryset=(
            ProcedureRevision.objects.select_related("checked_by")))), key=key)
    draft = procedure.draft
    if mode == "shown":
        revision = procedure.shown_revision
    elif mode == "draft":
        revision = draft
    else:
        revision = next((row for row in procedure.revisions.all()
                         if row.number == number), None)
    if revision is None:
        raise Http404
    showing_draft = mode != "revision" and not revision.checked
    signed_in = request.user.is_authenticated
    active = signed_in and mode != "revision" and not procedure.withdrawn
    entries = list(active_entries().filter(procedure=procedure))
    widgets = procedure_widgets(procedure, revision, entries, active)
    summary_html = (markdown.render_section(revision.summary).html
                    if revision.summary else "")
    show_summary = bool(summary_html) or showing_draft
    body_sections = []
    for slug, heading in SECTIONS.items():
        if slug == "summary":
            continue
        value = getattr(revision, section_field(slug))
        if not value and not showing_draft:
            continue
        html = markdown.render_section(value).html if value else ""
        items = html.count("<li>") if html else 0
        hint = (ngettext("%(count)d item", "%(count)d items", items)
                % {"count": items}) if items else ""
        body_sections.append({
            "slug": slug, "heading": heading, "html": html,
            "open": True, "hint": hint,
        })
    scope_hint = ""
    if not procedure.general and len(entries) == 1:
        products = entries[0].products
        if len(products) == 1 and products[0].yield_percent is not None:
            scope_hint = f"{_format_yield(products[0].yield_percent)} %"
    elif procedure.general and entries:
        scope_hint = str(len(entries))
    contents: list[dict[str, Any]] = []
    if show_summary:
        contents.append({
            "id": "sec-summary", "label": SECTIONS["summary"], "hint": "",
        })
    contents.append({
        "id": "sec-scope", "label": _("Scope"), "hint": scope_hint,
    })
    reagent_count = len(widgets["reagents"])
    contents.append({
        "id": "sec-reagents", "label": _("Reagents"),
        "hint": str(reagent_count) if reagent_count else "",
    })
    for section in body_sections:
        contents.append({
            "id": f"sec-{section['slug']}", "label": section["heading"],
            "hint": section["hint"],
        })
    return render(request, "collection/procedure.html", {
        **widgets,
        "mode": mode, "draft": draft, "active": active,
        "can_restore": (signed_in and mode != "revision"
                        and procedure.withdrawn),
        "edit_draft": active and showing_draft,
        "is_author": any(row.user_id == request.user.pk
                         for row in widgets["authors"]),
        "seen": revision.edited_at.isoformat(),
        "show_summary": show_summary, "summary_html": summary_html,
        "sections": body_sections, "contents": contents,
        "lab_work": _lab_work(procedure) if mode != "revision" else None,
        "history": history_for(revision if mode == "draft" else procedure),
    })


@write_view
def procedure_new(request: HttpRequest) -> HttpResponse:
    """Show the creation form and send a successful save to the new page."""
    form = NewProcedureForm(request.POST if request.method == "POST" else None,
                            auto_id=dialogs.dialog_auto_id(request))

    def save(data: dict[str, Any]) -> HttpResponse:
        """Create a procedure with its first draft and open its page."""
        fields = {name: value for name, value in data.items()
                  if name != "title"}
        with _procedure_write():
            procedure = Procedure(key=_next_key(Procedure, "OSDB-"), **fields)
            _save(procedure, request)
            revision = ProcedureRevision(
                procedure=procedure, number=1, title=data["title"])
            _save(revision, request)
            _save(RevisionAuthor(revision=revision, user=request.user,
                                 position=1), request)
        return _go(request, procedure.get_absolute_url())

    return _form(request, form, _("New procedure"),
                 reverse("collection:catalogue"), save)


@write_view
def draft_edit(request: HttpRequest, key: str, number: int, part: str,
               section: str | None = None) -> HttpResponse:
    procedure = _object(request, Procedure, key)
    revision = _revision(procedure, number)
    if procedure.withdrawn or (request.method != "POST" and revision.checked):
        raise Http404
    kwargs = {"revision": revision, "auto_id": dialogs.dialog_auto_id(request)}
    posted = request.POST if request.method == "POST" else None
    target = _shown_draft_url(procedure)
    context = {"cancel": target, "context_line": str(revision)}
    template = dialogs.FORM_TEMPLATE
    if part == "section":
        if section not in SECTIONS:
            raise Http404
        title = SECTIONS[section]
        form = SectionForm(posted, section=section, heading=title, **kwargs)
        context["preview_template"] = "collection/preview.html"
    elif part == "details":
        title = _("Edit details")
        form = DetailsForm(posted, **kwargs)
    elif part == "authors":
        title = _("Edit authors")
        form = AuthorsForm(posted, **kwargs)
    else:
        title = _("Edit reagents")
        form = ReagentsForm(posted, **kwargs)
        template = ROWS
    context["title"] = title

    if posted is not None:
        if not _matches(request, revision):
            form.add_error(None, STALE)
        elif form.is_valid():
            data = form.cleaned_data
            if part == "section":
                preview = markdown.render_section(data["text"])
                if "preview" in posted:
                    context["preview"] = preview
                elif preview.missing:
                    for href in preview.missing:
                        form.add_error("text", _(
                            "Record not found for %(target)s.")
                            % {"target": href})
                else:
                    _save(revision, request,
                          {section_field(section): data["text"]})
                    return dialogs.finish(request, target)
            elif part == "details":
                _save(revision, request,
                      {name: data[name] for name in DETAILS})
                return dialogs.finish(request, target)
            else:
                if part == "authors":
                    _remove(revision.authors.all(), request)
                    rows = [RevisionAuthor(revision=revision,
                                           position=position, user=user)
                            for position, user
                            in enumerate(data["authors"], 1)]
                else:
                    _remove(revision.reagents.all(), request)
                    rows = [Reagent(revision=revision, position=position,
                                    **row)
                            for position, row
                            in enumerate(data["reagents"], 1)]
                for row in rows:
                    _save(row, request)
                if not rows:
                    _save(revision, request, {})
                return dialogs.finish(request, target)
    return dialogs.render_form(request, form, context, template)


@write_view
def check(request: HttpRequest, key: str, number: int) -> HttpResponse:
    """Confirm the check of revision NUMBER of procedure KEY, and check it.

    A GET shows the confirmation, which posts the query's ``seen`` and
    ``next``. A POST checks the revision for a user who is not among its
    authors when its ``edited_at`` matches the posted ``seen``, leading
    to the procedure's page; in a dialog it refreshes the page the
    dialog was opened from when that is the procedure's page. A refused
    POST changes nothing: in a dialog it shows the confirmation again
    with the refusal, otherwise it leads back with the refusal as a
    message. A withdrawn procedure answers 404 to a GET.
    """
    procedure = _object(request, Procedure, key)
    revision = _revision(procedure, number)
    target = procedure.get_absolute_url()
    data = request.POST if request.method == "POST" else request.GET
    form = forms.Form(request.POST if request.method == "POST" else None)
    context = {
        "title": _("Check revision"), "revision": revision,
        "seen": data.get("seen", ""), "next": data.get("next", ""),
        "cancel": dialogs.safe_next(request) or target,
        "context_line": f"{key} {revision.title}",
    }
    if request.method != "POST":
        if procedure.withdrawn:
            raise Http404
        return dialogs.render_form(request, form, context, CHECK_FORM)
    shown = procedure.shown_revision
    from_draft = (shown and shown.pk != revision.pk) or (
        dialogs.safe_next(request) == _draft_url(procedure))
    if procedure.withdrawn:
        refusal = WITHDRAWN
    elif not _matches(request, revision):
        refusal = STALE
    elif revision.authors.filter(user=request.user).exists():
        refusal = AUTHOR
    else:
        _save(revision, request, {
            "checked_by": request.user, "checked_at": timezone.now()})
        text = (_("%(key)s revision %(number)s checked.")
                % {"key": key, "number": number})
        if dialogs.for_dialog(request) and (
                request.htmx.current_url_abs_path != target):
            messages.success(request, text)
            return _go(request, target)
        return dialogs.saved(request, text, target)
    if dialogs.for_dialog(request):
        form.add_error(None, refusal)
        return dialogs.render_form(request, form, context, CHECK_FORM)
    messages.error(request, refusal)
    return redirect(_draft_url(procedure)
                    if from_draft and procedure.draft else target)


@write_view
@require_POST
def draft_new(request: HttpRequest, key: str) -> HttpResponse:
    procedure = _object(request, Procedure, key)
    source = procedure.shown_revision
    if source is None:
        raise Http404
    if procedure.withdrawn:
        messages.error(request, WITHDRAWN)
    elif procedure.draft:
        messages.error(request,
                       _("%(key)s already has a draft.") % {"key": key})
    else:
        fields = (*DETAILS, *(section_field(slug) for slug in SECTIONS))
        revision = ProcedureRevision(
            procedure=procedure, number=source.number + 1,
            **{name: getattr(source, name) for name in fields})
        _save(revision, request)
        for manager, model, names in (
                (source.authors, RevisionAuthor, ("position", "user_id")),
                (source.reagents, Reagent,
                 ("position", "substance_id", "amount", "unit", "note"))):
            for row in manager.values(*names):
                _save(model(revision=revision, **row), request)
        return redirect(_draft_url(procedure))
    return redirect(_list_return(request) or procedure)


@write_view
def classification(request: HttpRequest, key: str) -> HttpResponse:
    procedure = _object(request, Procedure, key)
    if procedure.withdrawn:
        raise Http404
    form = ClassificationForm(
        request.POST if request.method == "POST" else None,
        procedure=procedure, auto_id=dialogs.dialog_auto_id(request))
    target = procedure.get_absolute_url()

    def save(data: dict[str, Any]) -> HttpResponse:
        with _procedure_write():
            _save(procedure, request, data)
        return dialogs.finish(request, target)

    return _form(request, form, _("Edit classification"), target, save)


@write_view
def scope_edit(request: HttpRequest, key: str,
               entry_id: int | None = None) -> HttpResponse:
    procedure = _object(request, Procedure, key)
    if procedure.withdrawn:
        raise Http404
    entry = (get_object_or_404(procedure.entries, pk=entry_id, withdrawn=False)
             if entry_id is not None else None)
    if (entry is None and not procedure.general
            and procedure.entries.filter(withdrawn=False).exists()):
        raise Http404
    posted = request.POST if request.method == "POST" else None
    if posted is None and entry and entry.in_use:
        raise Http404
    form = ScopeForm(posted, procedure=procedure, entry=entry,
                     auto_id=dialogs.dialog_auto_id(request))
    title = _("Edit entry") if entry else _("New entry")
    target = procedure.get_absolute_url()
    if posted is not None and entry and entry.in_use:
        form.add_error(None, ENTRY_IN_USE)

    def save(data: dict[str, Any]) -> HttpResponse:
        scope = entry
        if scope is None:
            last = procedure.entries.aggregate(last=Max("position"))["last"]
            scope = ScopeEntry(procedure=procedure, position=(last or 0) + 1)
        _save(scope, request, {"signature": data["signature"]})
        # Keep unchanged substances and their history when replacing a
        # row list.
        for role, desired in (
                (Role.SUBSTRATE, [(substance, None)
                                  for substance in data["substrates"]]),
                (Role.PRODUCT, [(row["product"], row["yield"])
                                for row in data["products"]])):
            current = {row.substance_id: row
                       for row in scope.substances.filter(role=role)}
            for position, (substance, yield_percent) in enumerate(desired, 1):
                row = current.pop(substance.pk, None)
                if row is None:
                    row = EntrySubstance(entry=scope, role=role,
                                         substance=substance)
                desired_yield = (None if yield_percent is None
                                 else float(yield_percent))
                if not row.pk or (row.position, row.yield_percent) != (
                        position, desired_yield):
                    _save(row, request, {"position": position,
                                         "yield_percent": desired_yield})
            _remove(current.values(), request)
        return dialogs.finish(request, target)

    return _form(request, form, title, target, save, template=ROWS)


def sequences_with_steps() -> QuerySet[Sequence]:
    """Return sequences with the target, steps and step substances loaded."""
    steps = Step.objects.select_related("entry__procedure").prefetch_related(
        Prefetch("entry__substances",
                 queryset=EntrySubstance.objects.select_related("substance")))
    return Sequence.objects.select_related("target").prefetch_related(
        Prefetch("steps", queryset=steps))


@require_safe
def sequence_page(request: HttpRequest, key: str) -> HttpResponse:
    """Show sequence KEY, its yields, orders and history, or raise 404."""
    sequence = get_object_or_404(
        sequences_with_steps().prefetch_related(
            "steps__entry__procedure__revisions"),
        key=key)
    steps = list(sequence.steps.all())
    step_rows, overall_yield = _sequence_yields(sequence, steps)
    orders = list(
        Order.objects.filter(sequence=sequence)
        .prefetch_related("tasks")
        .order_by("-pk")
    )
    return render(request, "collection/sequence.html", {
        "sequence": sequence, "reason": sequence.unusable_reason,
        "step_rows": step_rows, "overall_yield": overall_yield,
        "orders": orders, "history": history_for(sequence),
    })


@write_view
def sequence_edit(request: HttpRequest,
                  key: str | None = None) -> HttpResponse:
    """Show or save a sequence form and open the page of a new sequence."""
    sequence = _object(request, Sequence, key) if key else None
    if sequence and sequence.withdrawn:
        raise Http404
    form = SequenceForm(request.POST if request.method == "POST" else None,
                        sequence=sequence,
                        auto_id=dialogs.dialog_auto_id(request))
    title = _("Edit details") if sequence else _("New sequence")
    target = sequence.get_absolute_url() if sequence else (
        reverse("collection:sequence_list"))

    def save(data: dict[str, Any]) -> HttpResponse:
        """Save the sequence and answer for a refresh or a new page."""
        if sequence:
            _save(sequence, request, data)
            return dialogs.finish(request, target)
        with transaction.atomic():
            created = Sequence(key=_next_key(Sequence, "SEQ-"), **data)
            _save(created, request)
        return _go(request, created.get_absolute_url())

    return _form(request, form, title, target, save)


@write_view
def sequence_steps(request: HttpRequest, key: str) -> HttpResponse:
    sequence = _object(request, Sequence, key)
    if sequence.withdrawn:
        raise Http404
    posted = request.POST if request.method == "POST" else None
    if posted is not None:
        lock_entry_procedures(StepsForm.posted_entry_ids(posted),
                              sequence=sequence)
    form = StepsForm(posted, sequence=sequence,
                     auto_id=dialogs.dialog_auto_id(request))
    target = sequence.get_absolute_url()

    def save(data: dict[str, Any]) -> HttpResponse:
        _remove(sequence.steps.all(), request)
        for position, entry in enumerate(data["entries"], 1):
            _save(Step(sequence=sequence, entry=entry, position=position),
                  request)
        return dialogs.finish(request, target)

    return _form(request, form, _("Edit steps"), target, save, template=ROWS)


@write_view
def withdraw(request: HttpRequest, key: str, kind: str,
             entry_id: int | None = None) -> HttpResponse:
    parent = _object(request, Sequence if kind == "sequence" else Procedure,
                     key)
    if parent.withdrawn:
        raise Http404
    record = (get_object_or_404(parent.entries, pk=entry_id, withdrawn=False)
              if entry_id is not None else parent)
    title = (_("Withdraw entry") if entry_id is not None
             else pgettext("collection", "Withdraw"))
    selected = dialogs.safe_next(request)
    target = parent.get_absolute_url()
    if entry_id is not None and selected == _draft_url(parent):
        target = selected
    form = forms.Form(request.POST if request.method == "POST" else None)

    def save(data: dict[str, Any]) -> HttpResponse:
        _save(record, request, {"withdrawn": True})
        if entry_id is None and dialogs.for_dialog(request):
            current = request.htmx.current_url_abs_path
            if current and current != target:
                return _go(request, target)
        return dialogs.finish(request, target)

    return _form(request, form, title, target, save,
                 template="collection/withdraw_form.html",
                 context_line=str(record))


@write_view
@require_POST
def restore(request: HttpRequest, key: str, kind: str) -> HttpResponse:
    record = _object(request, Sequence if kind == "sequence" else Procedure,
                     key)
    if isinstance(record, Procedure) and record.journal_entry_id and (
            Procedure.objects.filter(
                withdrawn=False, journal_entry_id=record.journal_entry_id)
            .exclude(pk=record.pk).exists()):
        messages.error(request, JOURNAL_ENTRY_TAKEN)
        return redirect(_list_return(request) or record)
    if record.withdrawn:
        try:
            with _procedure_write():
                _save(record, request, {"withdrawn": False})
        except ValidationError as refused:
            messages.error(request, refused.messages[0])
            return redirect(_list_return(request) or record)
    return redirect(record)
