"""The substance and vocabulary pages of the registry."""

from collections import Counter
from decimal import Decimal
from typing import Any
from urllib.parse import urlencode

from django.db.models import Count
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.vary import vary_on_cookie, vary_on_headers

from collection import routes
from collection.models import EntrySubstance, Procedure, Role, Sequence
from inventory.figures import newest_first, open_amounts
from inventory.models import (Article, ArticleCategory, Batch, DeliveryNote,
                              Item, Movement, Recipient, StoragePlace,
                              Supplier, Vessel)
from orgsyndb_web.dialogs import (dialog_auto_id, form_page, form_view,
                                  safe_next, saved)
from orgsyndb_web.lists import (SortOrder, Section, SortColumn,
                                htmx_detail_or_redirect,
                                htmx_list_push_url, list_view, pick_selected,
                                section, sort_value, split_major)
from registry.forms import SubstanceForm
from registry.models import Substance, SubstanceClass
from tasks.models import Order
from vocabulary.forms import term_form
from vocabulary.models import (BaseTerm, ChemicalClass, Group, Project,
                               ReactionType, filed_under, is_tree,
                               term_id, tree_order)

REGISTRY = "/registry/"
SUBSTANCE_COOKIE = "substance-list-view"
SUBSTANCE_SPLIT_COOKIE = "substance-list-split"
SUBSTANCE_COLUMNS: tuple[SortColumn, ...] = (
    SortColumn("name", gettext_lazy("Name"),
               lambda s: sort_value(s.shown_name)),
    SortColumn("short_name", gettext_lazy("Short name"),
               lambda s: sort_value(s.short_name)),
    SortColumn("group", gettext_lazy("Inventory group"),
               lambda s: sort_value(s.group.shown_label if s.group else "")),
    SortColumn("classes", gettext_lazy("Chemical classes"),
               lambda s: sort_value(next(
                   (t.shown_label for t in s.chemical_classes.all()), ""))),
    SortColumn("formula", gettext_lazy("Formula"),
               lambda s: sort_value(s.formula)),
    SortColumn("molar_mass", gettext_lazy("Molar mass"),
               lambda s: sort_value(s.mw)),
)
SUBSTANCE_CLASSES = {
    "name": "col-strong col-name",
    "molar_mass": "number",
    "formula": "col-strong",
}
# The vocabularies by the names of their pages, each with its model and
# its heading, in the order of their tabs.
VOCABULARIES: dict[str, tuple[type[BaseTerm], Any]] = {
    "chemical-classes": (ChemicalClass, gettext_lazy("Chemical classes")),
    "reaction-types": (ReactionType, gettext_lazy("Reaction types")),
    "groups": (Group, gettext_lazy("Inventory groups")),
    "projects": (Project, gettext_lazy("Projects")),
    "recipients": (Recipient, gettext_lazy("Recipients")),
    "suppliers": (Supplier, gettext_lazy("Suppliers")),
    "storage-places": (StoragePlace, gettext_lazy("Storage places")),
    "article-categories": (ArticleCategory,
                           gettext_lazy("Article categories")),
}


def substance_url(substance: Substance) -> str:
    """Return the path of SUBSTANCE's page."""
    return f"{REGISTRY}substances/{substance.pk}/"


def searched(substance: Substance) -> str:
    """The text the list's search looks in, folded for a comparison
    regardless of case: the names, the short name and the CAS
    number."""
    return "\n".join([substance.name, substance.name_de,
                      substance.short_name, substance.cas]).casefold()


def _substance_detail_context(substance: Substance) -> dict[str, Any]:
    """Return the details-pane context for SUBSTANCE."""
    items = sorted(Item.objects.filter(article_id=substance.pk)
                   .select_related("article__substance"),
                   key=Item.sort_key)
    batches = newest_first(Batch.objects.filter(substance=substance))
    stock = open_amounts(batches)
    return {
        "detail_substance": substance,
        "detail_classes": [term for term, _depth in tree_order(
            substance.chemical_classes.all())],
        "detail_items": items,
        "detail_batches": [(batch, stock[batch.pk]) for batch in batches],
        "detail_orders": sorted(
            Order.objects.filter(substance=substance)
            .prefetch_related("tasks"),
            key=lambda order: order.serial),
    }


@vary_on_cookie
@vary_on_headers("HX-Request")
def substance_list(request: HttpRequest) -> HttpResponse:
    """List the substances, by name regardless of case by default: those
    whose names, short name or CAS number hold the query's ``q``
    regardless of case, filed under the inventory group ``group`` or a
    group below it, and of the chemical class ``class`` or a class below
    it, each condition left out when its parameter is empty."""
    query = request.GET.get("q", "").strip()
    group = request.GET.get("group", "").strip()
    chemical_class = request.GET.get("class", "").strip()
    group_id = term_id(group)
    class_id = term_id(chemical_class)
    order = SortOrder.from_query(request.GET, SUBSTANCE_COLUMNS, "name")
    words = query.casefold()
    every = Substance.objects.select_related("group", "article") \
        .prefetch_related("chemical_classes").defer("structure_svg")
    if group:
        every = every.filter(group__in=filed_under(Group, group_id))
    if chemical_class:
        every = every.filter(chemical_classes__in=filed_under(
            ChemicalClass, class_id)).distinct()
    shown = sorted((substance for substance in every
                    if not words or words in searched(substance)),
                   key=lambda substance: (substance.shown_name.casefold(),
                                          substance.pk))
    shown = order.ordered(shown)
    chosen, selected_key = pick_selected(
        shown, request.GET.get("selected", ""), lambda s: s.pk)
    groups = tree_order(Group.objects.all())
    classes = tree_order(ChemicalClass.objects.all())
    filter_pairs: list[tuple[str, str]] = []
    if query:
        filter_pairs.append(("q", query))
    if group:
        filter_pairs.append(("group", group))
    if chemical_class:
        filter_pairs.append(("class", chemical_class))
    detail = (_substance_detail_context(chosen) if chosen
              else {"detail_substance": None, "detail_classes": [],
                    "detail_items": [], "detail_batches": [],
                    "detail_orders": []})
    response = render(request, "registry/list.html", {
        "substances": shown,
        **detail,
        "selected": selected_key,
        "order": order,
        "headers": order.headers(REGISTRY, filter_pairs, selected_key,
                                 SUBSTANCE_CLASSES),
        "view": list_view(request, SUBSTANCE_COOKIE),
        "major": split_major(request, SUBSTANCE_SPLIT_COOKIE, "first"),
        "q": query, "group": group,
        "chemical_class": chemical_class,
        "group_id": group_id, "class_id": class_id,
        "groups": groups,
        "classes": classes,
        "group_unknown": bool(group) and all(
            term.pk != group_id for term, _ in groups),
        "class_unknown": bool(chemical_class) and all(
            term.pk != class_id for term, _ in classes),
        "section": section(_("Substances"), REGISTRY, (
            (REGISTRY, _("Substances"), Substance.objects.count()),)),
    })
    pairs = [*filter_pairs, *order.pairs()]
    if selected_key:
        pairs.append(("selected", selected_key))
    return htmx_list_push_url(
        request, response,
        f"{REGISTRY}?{urlencode(pairs)}" if pairs else REGISTRY)


@vary_on_headers("HX-Request", "HX-Current-URL")
def substance_detail(request: HttpRequest, pk: int) -> HttpResponse:
    """Answer an htmx request with the details pane of substance with ID PK,
    or redirect non-htmx requests to the substance list with ``selected``
    naming the substance. Answer 404 for an unknown ID."""
    substance = get_object_or_404(
        Substance.objects.select_related("group", "article")
        .prefetch_related("chemical_classes").defer("structure_svg"),
        pk=pk)
    return htmx_detail_or_redirect(
        request, REGISTRY, substance.pk, "registry/list.html#detail",
        lambda: _substance_detail_context(substance))


def shown_yield(value: float | None) -> Decimal | None:
    """Return VALUE, a yield kept as a float, as the decimal it was
    written as, or None."""
    return None if value is None else Decimal(repr(value))


def kept_rows(substance: Substance, role: Role) -> Any:
    """Return the rows of SUBSTANCE in ROLE among the entries that are
    not withdrawn, of procedures that are not withdrawn."""
    return EntrySubstance.objects.filter(
        substance=substance, role=role, entry__withdrawn=False,
        entry__procedure__withdrawn=False)


def made_by(substance: Substance) -> list[dict[str, Any]]:
    """Return what makes SUBSTANCE, by procedure ID and then entry
    position: per specific procedure or entry of a general one, a table
    of ``procedure``, its row; ``entry``, the entry's position for a
    general procedure, else None; and ``yield_percent``, a decimal or
    None."""
    rows = kept_rows(substance, Role.PRODUCT).select_related(
        "entry__procedure").order_by("entry__procedure__key",
                                     "entry__position")
    return [{"procedure": row.entry.procedure,
             "entry": row.entry.position
             if row.entry.procedure.general else None,
             "yield_percent": shown_yield(row.yield_percent)}
            for row in rows]


def used_in(substance: Substance) -> list[Procedure]:
    """Return the procedures that start from SUBSTANCE, by ID."""
    named = kept_rows(substance, Role.SUBSTRATE).values("entry__procedure")
    return list(Procedure.objects.filter(pk__in=named).order_by("key"))


def route(substance: Substance) -> list[dict[str, Any]]:
    """Return SUBSTANCE's route tree (``routes.route_tree``), its steps
    holding the procedure's row under ``procedure`` and the yield as a
    decimal, and their substrates the substance's row under
    ``substance``; an empty list when it has none."""
    tree = routes.route_tree(substance.pk, routes.steps())
    procedures: set[str] = set()
    substance_ids: set[int] = set()

    def collect(steps: list[dict[str, Any]]) -> None:
        for step in steps:
            procedures.add(step["procedure"])
            for item in step["substrates"]:
                substance_ids.add(item["substance"])
                collect(item["steps"])

    collect(tree)
    rows = {row.key: row for row in
            Procedure.objects.filter(key__in=procedures)}
    found = {row.pk: row for row in
             Substance.objects.filter(id__in=substance_ids)}

    def resolve(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
        return [{"procedure": rows[step["procedure"]],
                 "entry": step.get("entry"),
                 "yield_percent": shown_yield(step["yield_percent"]),
                 "substrates": [{"substance": found[item["substance"]],
                                 "steps": resolve(item["steps"]),
                                 "more": item["more"]}
                                for item in step["substrates"]]}
                for step in steps]

    return resolve(tree)


def substance_page(request: HttpRequest, pk: int) -> HttpResponse:
    """Show the substance with ID PK with its fields, the procedures that make
    it and that start from it, the sequences whose target it is, its
    route tree, its article's items with a link to the article's page,
    its batches and its orders; answer 404 for an unknown ID."""
    substance = get_object_or_404(
        Substance.objects.select_related("group").defer("structure_svg"),
        pk=pk)
    items = sorted(Item.objects.filter(article_id=substance.pk)
                   .select_related("article__substance"),
                   key=Item.sort_key)
    batches = newest_first(Batch.objects.filter(substance=substance))
    stock = open_amounts(batches)
    return render(request, "registry/substance.html", {
        "substance": substance,
        "classes": [term for term, _depth in tree_order(
            substance.chemical_classes.all())],
        "made_by": made_by(substance),
        "used_in": used_in(substance),
        "sequences": Sequence.objects.filter(
            target=substance, withdrawn=False).order_by("key"),
        "route": route(substance),
        "items": items,
        "has_article": Article.objects.filter(pk=substance.pk).exists(),
        "batches": [(batch, stock[batch.pk]) for batch in batches],
        "orders": sorted(
            Order.objects.filter(substance=substance)
            .prefetch_related("tasks"),
            key=lambda order: order.serial),
    })


def record_form(request: HttpRequest, form: Any, title: str, cancel: str,
                done: Any, context_line: str = "", created: bool = False,
                width: str = "narrow") -> HttpResponse:
    """Show FORM headed TITLE, with CONTEXT_LINE naming the record it
    changes, or save the posted, valid FORM and answer the save with a
    message naming the record (see ``saved``); a form with errors shows
    again.

    The path DONE gives for the saved record is where a page leads, and
    CANCEL is where cancelling leads. CREATED tells that the form makes
    a record, which a main list of its kind selects after the save. WIDTH
    is the width of the form in a dialog.
    """

    def book(data: dict[str, Any]) -> HttpResponse:
        record = form.save() if created or form.has_changed() \
            else form.instance
        return saved(request, _("%(record)s saved.") % {"record": record},
                     done(record), record, created=created)

    return form_page(request, form, book, {
        "title": title, "context_line": context_line, "cancel": cancel,
        "width": width})


# The headers of a structure image: it runs no script and loads nothing
# from elsewhere, and is taken for nothing but SVG.
IMAGE_HEADERS = {
    "Content-Security-Policy": "default-src 'none'; style-src "
                               "'unsafe-inline'",
    "X-Content-Type-Options": "nosniff",
}


def structure_image(request: HttpRequest, pk: int) -> HttpResponse:
    """Return the stored SVG of substance PK with IMAGE_HEADERS.

    Answer 404 if the substance is unknown or has no molfile.
    """
    found = Substance.objects.filter(pk=pk).exclude(molfile="") \
        .values_list("structure_svg", flat=True).first()
    if found is None:
        raise Http404
    return HttpResponse(found, content_type="image/svg+xml",
                        headers=IMAGE_HEADERS)


@form_view
@vary_on_headers("HX-Target")
def substance_new(request: HttpRequest) -> HttpResponse:
    """Create a substance with its chemical classes and return its choice
    to an opening dialog. A safe local next path sets the page return URL.
    """
    return_to = safe_next(request)
    posted = request.method == "POST"
    form = SubstanceForm(request.POST if posted else None,
                         request.FILES if posted else None,
                         auto_id=dialog_auto_id(request))

    def book(data: dict[str, Any]) -> HttpResponse:
        record = form.save()
        return saved(
            request, _("%(record)s saved.") % {"record": record},
            return_to or substance_url(record), record, created=True,
            extra={"key": str(record.pk),
                   "label": f"{record.shown_name} · ID {record.pk}"})

    return form_page(request, form, book, {
        "title": _("New substance"), "cancel": return_to or REGISTRY,
        "width": "wide",
    })


@form_view
def substance_edit(request: HttpRequest, pk: int) -> HttpResponse:
    """Change the substance with ID PK, or answer 404 if it is unknown."""
    substance = get_object_or_404(Substance, pk=pk)
    return record_form(
        request, SubstanceForm(request.POST or None, request.FILES or None,
                               instance=substance,
                               auto_id=dialog_auto_id(request)),
        _("Edit"), substance_url(substance), substance_url,
        context_line=substance.shown_name, width="wide")


def vocabulary_of(name: str) -> tuple[type[BaseTerm], Any]:
    """Return the model and the heading of the vocabulary whose page is
    NAME; raise Http404 for any other name."""
    if name not in VOCABULARIES:
        raise Http404
    return VOCABULARIES[name]


# The rows that name a term of each vocabulary, by model: pairs of
# manager and the field that names the term.
NAMED_BY: dict[type[BaseTerm], tuple[tuple[Any, str], ...]] = {
    ChemicalClass: ((SubstanceClass.objects, "chemical_class"),),
    Group: ((Substance.objects, "group"),),
    Project: ((Procedure.objects, "project"),),
    ReactionType: ((Procedure.objects, "reaction_type"),),
    ArticleCategory: ((Article.objects, "category"),),
    Recipient: ((DeliveryNote.objects, "recipient"),
                (Movement.objects, "recipient")),
    Supplier: ((Batch.objects, "supplier"),),
    StoragePlace: ((Item.objects, "place"), (Vessel.objects, "location")),
}


def uses(model: type[BaseTerm]) -> Counter[int]:
    """Return how many records name each term of MODEL, by the term's
    ID: substances for the chemical classes and the inventory groups,
    procedures of the collection, withdrawn ones included, for the
    projects and the reaction types, articles for the article
    categories, delivery notes and deliveries for the recipients,
    batches for the suppliers, and items and vessels for the storage
    places."""
    counts: Counter[int] = Counter()
    for rows, field in NAMED_BY[model]:
        counts.update(dict(rows.filter(**{f"{field}__isnull": False})
                           .values(field).annotate(count=Count("pk"))
                           .values_list(field, "count")))
    return counts


def vocabulary_section(current: str) -> Section:
    """Return the section of the master data for the menu band: one tab
    per vocabulary, in the order of VOCABULARIES, each with its number of
    terms, marking CURRENT, the path of the vocabulary page shown."""
    return section(_("Master data"), current, [
        (f"{REGISTRY}{name}/", heading, model.objects.count())
        for name, (model, heading) in VOCABULARIES.items()])


def vocabulary_page(request: HttpRequest, vocabulary: str) -> HttpResponse:
    """List the terms of VOCABULARY in tree order, each with its depth
    and the number of records that name it (``uses``), under the menu
    band of the master data; answer 404 for an unknown vocabulary."""
    model, heading = vocabulary_of(vocabulary)
    counts = uses(model)
    terms = model.objects.select_related("parent") if is_tree(model) \
        else model.objects.all()
    return render(request, "registry/vocabulary.html", {
        "name": vocabulary,
        "heading": heading,
        "tree": is_tree(model),
        "terms": [(term, depth, counts[term.pk])
                  for term, depth in tree_order(terms)],
        "section": vocabulary_section(f"{REGISTRY}{vocabulary}/"),
    })


@form_view
@vary_on_headers("HX-Target")
def term_new(request: HttpRequest, vocabulary: str) -> HttpResponse:
    """Create a term of VOCABULARY and return its choice to the dialog.

    A safe local next path sets the page return URL. An unknown
    vocabulary answers 404.
    """
    model, heading = vocabulary_of(vocabulary)
    target = safe_next(request) or f"{REGISTRY}{vocabulary}/"
    posted = request.method == "POST"
    form = term_form(model, data=request.POST if posted else None,
                     auto_id=dialog_auto_id(request))

    def book(data: dict[str, Any]) -> HttpResponse:
        record = form.save()
        return saved(
            request, _("%(record)s saved.") % {"record": record},
            target, record,
            extra={"key": str(record.pk),
                   "label": record.path if is_tree(model)
                   else record.shown_label})

    return form_page(request, form, book, {
        "title": _("New term: %(vocabulary)s") % {"vocabulary": heading},
        "cancel": target,
    })


@form_view
def term_edit(request: HttpRequest, vocabulary: str, pk: int
              ) -> HttpResponse:
    """Edit term PK of VOCABULARY or answer 404 if either is unknown."""
    model = vocabulary_of(vocabulary)[0]
    term = get_object_or_404(model, pk=pk)
    page = f"{REGISTRY}{vocabulary}/"
    return record_form(
        request, term_form(model, term, data=request.POST or None),
        _("Edit"), page, lambda term: page, context_line=str(term))
