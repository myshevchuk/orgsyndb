"""Procedure and sequence lists and their read-only details panes."""

from collections import Counter
from collections.abc import Callable, Iterable, Sequence as Rows
from dataclasses import dataclass
from datetime import date
from typing import Any
from urllib.parse import urlencode, urlsplit

from django.db.models import (
    Exists, OuterRef, Prefetch, Q, QuerySet, prefetch_related_objects,
)
from django.http import Http404, HttpRequest, HttpResponse, QueryDict
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _, pgettext_lazy
from django.views.decorators.http import require_GET, require_safe
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from collection import markdown
from collection.models import (
    EntrySubstance, Procedure, ProcedureRevision, Reagent, Sequence, Status,
)
from collection.views import (
    active_entries, procedure_widgets, sequences_with_steps,
)
from orgsyndb_web.lists import (
    SortOrder, SortColumn, clean_choice, detail_query, htmx_detail_or_redirect,
    htmx_list_push_url, list_view, pick_selected, section, sort_value,
    split_major,
)
from vocabulary.models import (BaseTerm, Project, ReactionType, filed_under,
                               term_id, tree_order)

PROCEDURES = _("Procedures")
SEQUENCES = pgettext_lazy("collection", "Sequences")
USABLE = _("Usable")
UNUSABLE = _("Not usable")
WITHDRAWN = _("Withdrawn")
ACTIVE = _("Active")
ALL = _("All")
PROCEDURE_STATES = {
    "active": ACTIVE,
    "draft": _("Draft"),
    "checked": _("Checked"),
    "withdrawn": WITHDRAWN,
    "all": ALL,
}
SEQUENCE_STATES = {
    "active": ACTIVE,
    "usable": USABLE,
    "unusable": UNUSABLE,
    "withdrawn": WITHDRAWN,
    "all": ALL,
}
KINDS = {"": ALL, "general": _("General"), "specific": _("Specific")}
SUBSTANCE_FIELDS = ("name", "name_de", "short_name", "cas")
COLUMN_CLASSES = {"title": "col-strong", "state": "col-strong"}


@dataclass(frozen=True)
class ProcedureRow:
    """The displayed revision, products and date of a procedure row."""

    record: Procedure
    revision: ProcedureRevision
    products: list[str]
    as_of: date


@dataclass(frozen=True)
class SequenceRow:
    """A sequence row with its step count, state and usability reason."""

    record: Sequence
    step_count: int
    state: str
    reason: str

    @property
    def state_label(self) -> str:
        """Return the sequence state label in the active language."""
        return str(SEQUENCE_STATES[self.state])


PROCEDURE_COLUMNS = (
    SortColumn("id", _("ID"), lambda row: sort_value(row.record.key)),
    SortColumn("title", _("Title"),
               lambda row: sort_value(row.revision.title)),
    SortColumn("reaction_type", _("Reaction type"),
               lambda row: sort_value(row.record.reaction_type.shown_label)),
    SortColumn("project", _("Project"), lambda row: sort_value(
        row.record.project.shown_label if row.record.project else None)),
    SortColumn("products", _("Products"), lambda row: sort_value(
        row.products[0] if row.products else None)),
    SortColumn("revision", _("Rev."), lambda row: row.revision.number),
    SortColumn("date", _("As of"), lambda row: row.as_of),
    SortColumn("state", _("State"),
               lambda row: sort_value(row.record.state_label)),
)
SEQUENCE_COLUMNS = (
    SortColumn("id", _("ID"), lambda row: sort_value(row.record.key)),
    SortColumn("title", _("Title"), lambda row: sort_value(row.record.title)),
    SortColumn("target", pgettext_lazy("sequence list", "Target"),
               lambda row: sort_value(row.record.target.shown_name)),
    SortColumn("steps", _("Steps"), lambda row: row.step_count),
    SortColumn("state", _("State"),
               lambda row: sort_value(row.state_label)),
)


def _substance_search(path: str, words: str) -> Q:
    """Match WORDS in any searchable field of the substance at PATH."""
    return Q(*((f"{path}__{field}__icontains", words)
               for field in SUBSTANCE_FIELDS), _connector=Q.OR)


def _procedures(words: str = "") -> QuerySet[Procedure]:
    """Return procedures with revisions and active scope entries loaded.

    With WORDS, each procedure and revision also carries its SQL
    substance-search match, for the scope and reagents respectively.
    """
    revisions = ProcedureRevision.objects.select_related("checked_by")
    procedures = Procedure.objects.select_related(
        "reaction_type", "project", "journal_entry__notebook")
    if words and "\x00" not in words:
        scope = EntrySubstance.objects.filter(
            _substance_search("substance", words),
            entry__procedure_id=OuterRef("pk"), entry__withdrawn=False)
        reagents = Reagent.objects.filter(
            _substance_search("substance", words), revision_id=OuterRef("pk"))
        procedures = procedures.annotate(scope_matches=Exists(scope))
        revisions = revisions.annotate(reagents_match=Exists(reagents))
    return procedures.prefetch_related(
        Prefetch("revisions", queryset=revisions),
        Prefetch("entries", queryset=active_entries(),
                 to_attr="current_scope"))


def _procedure_rows(procedures: Iterable[Procedure], words: str,
                    state: str) -> list[ProcedureRow]:
    """Return rows with a shown revision that match WORDS and STATE."""
    rows = []
    folded = words.casefold()
    for procedure in procedures:
        revision = procedure.shown_revision
        if revision is None:
            continue
        if not _matches_state(procedure.state, state):
            continue
        if folded and not (
            folded in procedure.key.casefold()
            or folded in revision.title.casefold()
            or getattr(procedure, "scope_matches", False)
            or getattr(revision, "reagents_match", False)
        ):
            continue
        products = {
            row.substance_id: row.substance.shown_name
            for entry in procedure.current_scope for row in entry.products
        }
        as_of = timezone.localtime(
            revision.checked_at or revision.edited_at).date()
        rows.append(ProcedureRow(
            procedure, revision, list(products.values()), as_of))
    return rows


def _sequence_row(sequence: Sequence) -> SequenceRow:
    """Return the rendered state of SEQUENCE and its step count."""
    reason = sequence.unusable_reason
    state = ("withdrawn" if sequence.withdrawn else
             "unusable" if reason else "usable")
    return SequenceRow(sequence, len(sequence.steps.all()), state, reason)


def _matches_state(state: str, selected: str) -> bool:
    """Tell whether a record with STATE passes the SELECTED state filter."""
    return (selected in ("all", state)
            or (selected == "active" and state != "withdrawn"))


def _choices(name: str, label: Any, value: str, options: dict[str, Any],
             default: str = "") -> dict[str, Any]:
    """Return the context for a named filter with the given choices."""
    return {"name": name, "label": label, "value": value,
            "options": list(options.items()), "default": default}


def _term_choices(terms: Iterable[tuple[BaseTerm, int]]) -> dict[str, Any]:
    """Return the All choice and indented term labels by ID."""
    return {"": ALL, **{str(term.pk): "\u2002" * depth + term.shown_label
                        for term, depth in terms}}


def _catalogue_section(request: HttpRequest, kind: str,
                       totals: tuple[int, int]) -> dict[str, Any]:
    """Return the shared menu band and layout context for KIND."""
    procedures = reverse("collection:catalogue")
    sequences = reverse("collection:sequence_list")
    is_procedure = kind == "procedure"
    url = procedures if is_procedure else sequences
    view_cookie = f"{kind}-list-view"
    split_cookie = f"{kind}-list-split"
    return {
        "kind": kind, "is_procedure": is_procedure, "list_url": url,
        "heading": PROCEDURES if is_procedure else SEQUENCES,
        "section": section(PROCEDURES, url, [
            (procedures, PROCEDURES, totals[0]),
            (sequences, SEQUENCES, totals[1]),
        ]),
        "count_id": f"{kind}-counts",
        "view_cookie": view_cookie, "view": list_view(request, view_cookie),
        "split_cookie": split_cookie,
        "major": split_major(request, split_cookie),
    }


def _list_response[R: (ProcedureRow, SequenceRow)](
    request: HttpRequest, rows: Rows[R], columns: Rows[SortColumn],
    filters: list[tuple[str, str]], context: dict[str, Any],
    details: Callable[[R, str], dict[str, Any]],
) -> HttpResponse:
    """Render the list and push its canonical URL for HTMX requests."""
    order = SortOrder.from_query(request.GET, columns, "id")
    ordered = order.ordered(rows)
    chosen, selected = pick_selected(
        ordered, request.GET.get("selected", ""), lambda row: row.record.key)
    url = context["list_url"]
    pairs = [*filters, *order.pairs()]
    if selected:
        pairs.append(("selected", selected))
    canonical = f"{url}?{urlencode(pairs)}" if pairs else url
    response = render(request, "collection/list.html", {
        **context, "rows": ordered, "selected": selected, "order": order,
        "headers": order.headers(url, filters, selected, COLUMN_CLASSES),
        **(details(chosen, canonical) if chosen else {}),
    })
    return htmx_list_push_url(request, response, canonical)


def _procedure_detail_next(request: HttpRequest, key: str) -> str:
    """Return the procedure list URL for review refusals from the pane."""
    base = reverse("collection:catalogue")
    params = detail_query(request)
    current = request.htmx.current_url if request.htmx else None
    if current and urlsplit(current).path != base:
        params = QueryDict(mutable=True)
    params["selected"] = key
    return f"{base}?{params.urlencode()}"


def _procedure_detail(request: HttpRequest, row: ProcedureRow,
                      detail_next: str) -> dict[str, Any]:
    """Return the widgets, summary and review actions of the shown revision."""
    procedure = row.record
    widgets = procedure_widgets(procedure, row.revision,
                                procedure.current_scope)
    signed_in = request.user.is_authenticated
    active = signed_in and not procedure.withdrawn
    is_author = any(author.user_id == request.user.pk
                    for author in widgets["authors"])
    return {
        **widgets,
        "summary": markdown.render_section(row.revision.summary).html
        if row.revision.summary else "",
        "detail_active": active,
        "detail_can_restore": signed_in and procedure.withdrawn,
        "detail_can_check": active and not row.revision.checked
        and not is_author,
        "detail_can_new_draft": active and procedure.draft is None,
        "detail_seen": row.revision.edited_at.isoformat(),
        "detail_next": detail_next,
    }


def _sequence_detail(row: SequenceRow) -> dict[str, Any]:
    """Return the sequence pane's record, state and usability reason."""
    prefetch_related_objects(
        row.record.steps.all(), "entry__procedure__revisions")
    return {"sequence_detail": row}


@require_safe
@vary_on_cookie
@vary_on_headers("HX-Request")
def procedure_list(request: HttpRequest) -> HttpResponse:
    """Show the procedure list with cleaned filters, selection and order."""
    query = request.GET
    words = query.get("q", "").strip()
    types = _term_choices(tree_order(ReactionType.objects.all()))
    projects = _term_choices(tree_order(Project.objects.all()))
    reaction_id = term_id(query.get("type", "").strip())
    project_id = term_id(query.get("project", "").strip())
    reaction = clean_choice("" if reaction_id is None else str(reaction_id),
                            types)
    project = clean_choice("" if project_id is None else str(project_id),
                           projects)
    state = clean_choice(query.get("state", ""), PROCEDURE_STATES, "active")
    kind = clean_choice(query.get("kind", ""), KINDS)
    procedures = list(_procedures(words))
    counts = Counter(p.state for p in procedures)
    project_ids = filed_under(Project, project_id) if project else set()
    rows = _procedure_rows(
        (p for p in procedures
         if (not reaction or p.reaction_type_id == reaction_id)
         and (not project or p.project_id in project_ids)
         and (not kind or p.general == (kind == "general"))),
        words, state)
    context = _catalogue_section(request, "procedure", (
        counts[Status.CHECKED] + counts[Status.DRAFT],
        Sequence.objects.filter(withdrawn=False).count(),
    ))
    context.update({
        "counts": counts, "q": words, "search_label": _("Search procedures"),
        "filters": [
            _choices("type", _("Reaction type"), reaction, types),
            _choices("project", _("Project"), project, projects),
            _choices("state", _("State"), state, PROCEDURE_STATES, "active"),
            _choices("kind", _("Kind"), kind, KINDS),
        ],
    })
    filters = [(key, value) for key, value in (
        ("state", state if state != "active" else ""), ("type", reaction),
        ("project", project), ("kind", kind), ("q", words),
    ) if value]
    return _list_response(
        request, rows, PROCEDURE_COLUMNS, filters, context,
        lambda row, canonical: _procedure_detail(request, row, canonical))


@require_safe
@vary_on_cookie
@vary_on_headers("HX-Request")
def sequence_list(request: HttpRequest) -> HttpResponse:
    """Show the sequence list with cleaned filters, selection and order."""
    words = request.GET.get("q", "").strip()
    state = clean_choice(
        request.GET.get("state", ""), SEQUENCE_STATES, "active")
    sequences = sequences_with_steps()
    all_rows = [_sequence_row(sequence) for sequence in sequences]
    counts = Counter(row.state for row in all_rows)
    matching = None
    if words:
        matching = set()
        if "\x00" not in words:
            matching = set(Sequence.objects.filter(
                Q(key__icontains=words) | Q(title__icontains=words)
                | _substance_search("target", words)
                | Q(steps__entry__procedure__key__icontains=words)
            ).values_list("pk", flat=True))
    rows = [row for row in all_rows if _matches_state(row.state, state)
            and (matching is None or row.record.pk in matching)]
    context = _catalogue_section(request, "sequence", (
        Procedure.objects.filter(withdrawn=False).count(),
        counts["usable"] + counts["unusable"],
    ))
    context.update({
        "counts": counts, "q": words, "search_label": _("Search sequences"),
        "filters": [
            _choices("state", _("State"), state, SEQUENCE_STATES, "active"),
        ],
    })
    filters = [(key, value) for key, value in (
        ("state", state if state != "active" else ""), ("q", words),
    ) if value]
    return _list_response(
        request, rows, SEQUENCE_COLUMNS, filters, context,
        lambda row, _: _sequence_detail(row))


def _detail_response(
    request: HttpRequest, record: Procedure | Sequence, list_name: str,
    template: str, context: Callable[[], dict[str, Any]],
) -> HttpResponse:
    """Return the HTMX pane or redirect to a list that shows RECORD."""
    extra = (("state", "withdrawn"),) if (
        record.withdrawn and not request.htmx) else ()
    return htmx_detail_or_redirect(
        request, reverse(list_name), record.key, template, context,
        extra=extra)


@require_GET
@vary_on_headers("HX-Request", "HX-Current-URL")
def procedure_detail(request: HttpRequest, key: str) -> HttpResponse:
    """Serve the procedure pane or redirect to its list on a plain GET.

    An unknown ID or a procedure without a shown revision raises 404.
    """
    procedure = get_object_or_404(_procedures(), key=key)
    rows = _procedure_rows([procedure], "", "all")
    if not rows:
        raise Http404
    return _detail_response(
        request, procedure, "collection:catalogue",
        "collection/procedure_detail.html",
        lambda: _procedure_detail(
            request, rows[0], _procedure_detail_next(request, procedure.key)))


@require_GET
@vary_on_headers("HX-Request", "HX-Current-URL")
def sequence_detail(request: HttpRequest, key: str) -> HttpResponse:
    """Serve the sequence pane or redirect to its list on a plain GET.

    An unknown sequence ID raises 404.
    """
    sequence = get_object_or_404(
        sequences_with_steps(), key=key)
    return _detail_response(
        request, sequence, "collection:sequence_list",
        "collection/sequence_detail.html",
        lambda: _sequence_detail(_sequence_row(sequence)))
