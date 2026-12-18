"""The work of an order's stages and tasks: their actions, checks,
task forms and a run's journal entry."""

from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Q
from django.forms import Form
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from journal.entries import entry_for
from orgsyndb_web.dialogs import (for_dialog, form_view, render_form, saved,
                                  saved_again)
from orgsyndb_web.lists import parse_positive_int
from tasks.models import (RUN_ENTRY_STATES, TASK_PARENTS, ChecklistItem, Order,
                          Task, TaskKind)
from tasks.task_forms import TaskForm, checklist_formset, save_checklist
from tasks.task_kinds import (WORK_ACTIONS, add_analytics_checks, editable,
                              stage_actions, task_actions)
from tasks.views.outline import outline_response


@login_required
@require_POST
def run_journal(request: HttpRequest, number: str, pk: int) -> HttpResponse:
    """Set a run's journal entry and return to the order outline.

    Accept a notebook entry code and number or an empty value. Refuse
    invalid entries, entries another run names, and clearing an entry
    required by the run's status. An unknown run or order answers 404.
    """
    value = request.POST.get("journal_entry", "")
    code = value.strip()
    try:
        with transaction.atomic():
            order = get_object_or_404(Order.objects.select_for_update(),
                                      number=number)
            run = get_object_or_404(order.tasks, pk=pk, kind=TaskKind.RUN)
            if not code and run.status in RUN_ENTRY_STATES:
                raise ValidationError(_(
                    "This run needs a lab notebook entry."))
            entry = entry_for(code) if code else None
            if run.journal_entry_id != (entry.pk if entry else None):
                run.journal_entry = entry
                run._history_user = request.user
                run.save(update_fields=["journal_entry"])
    except ValidationError as refused:
        error = (_("Lab notebook %(code)s does not exist.") % {
            "code": code.partition("/")[0]}
                 if getattr(refused, "code", None) == "unknown"
                 else " ".join(refused.messages))
        if request.htmx:
            return outline_response(request, order, journal_run=run,
                                    journal_error=(pk, value, error))
        messages.error(request, error)
    else:
        messages.success(request, _("Lab notebook of %(run)s saved.")
                         % {"run": run.label})
    if request.htmx:
        return outline_response(request, order, journal_run=run)
    return redirect("order", number=number)


WORK_FORM = "tasks/work_form.html"


def _action_response(request: HttpRequest, order: Order,
                     applied: bool) -> HttpResponse:
    """Return the refreshed outline or redirect to the order page."""
    if not applied:
        messages.error(request, _("This action is unavailable for this work."))
    if request.htmx:
        return outline_response(request, order)
    return redirect("order", number=order.number)


def _locked_order(number: str) -> Order:
    """Return the locked order or raise Http404 for an unknown number."""
    return get_object_or_404(Order.objects.select_for_update(), number=number)


@login_required
@require_POST
def work_action(request: HttpRequest, number: str, pk: int, action: str,
                *, stage: bool = False) -> HttpResponse:
    """Apply a permitted stage or task action to an order's own record."""
    if action not in WORK_ACTIONS:
        raise Http404
    with transaction.atomic():
        order = _locked_order(number)
        if stage:
            stages = list(order.stages.all())
            work = next((stage for stage in stages if stage.pk == pk), None)
            if work is None:
                raise Http404
            allowed = stage_actions(order, stages).get(pk, [])
        else:
            work = get_object_or_404(order.tasks, pk=pk)
            allowed = task_actions(order, work)
        applied = action in allowed
        if applied:
            work.change_status(WORK_ACTIONS[action][0], timezone.localdate(),
                               request.user)
    return _action_response(request, order, applied)


@login_required
@require_POST
def check_toggle(request: HttpRequest, number: str, pk: int) -> HttpResponse:
    """Toggle a check of NUMBER and refresh or redirect to its outline."""
    with transaction.atomic():
        order = _locked_order(number)
        scope = Q(stage__order=order) | Q(task__order=order)
        check = get_object_or_404(ChecklistItem.objects.filter(scope), pk=pk)
        applied = editable(order)
        if applied:
            check.toggle(timezone.localdate(), request.user)
    return _action_response(request, order, applied)


def _form_order(request: HttpRequest, number: str) -> Order:
    """Return an order that permits work edits, locking it for a POST."""
    order = (_locked_order(number) if request.method == "POST"
             else get_object_or_404(Order, number=number))
    if not editable(order):
        raise PermissionDenied
    return order


def _new_task(order: Order, parent: str) -> Task:
    """Return a new task for PARENT or raise Http404."""
    if parent == "order":
        return Task(order=order)
    kind, _, key = parent.partition("-")
    ident = parse_positive_int(key)
    if ident is None:
        raise Http404
    if kind == "stage":
        return Task(order=order,
                    stage=get_object_or_404(order.stages, pk=ident))
    if kind == "task":
        return Task(order=order, parent=get_object_or_404(
            order.tasks, TASK_PARENTS, pk=ident))
    raise Http404


def _dialog_context(order: Order, title: str, parent: str = ""
                    ) -> dict[str, Any]:
    """Return the heading, parent context and closing link for a dialog."""
    return {
        "title": title,
        "context_line": (
            f"{order.number} / {parent}" if parent else order.number),
        "cancel": reverse("order", args=[order.number]),
    }


@form_view
def task_form(request: HttpRequest, number: str,
              pk: int | None = None) -> HttpResponse:
    """Show, create or edit a task and its checklist in one dialog."""
    with transaction.atomic():
        order = _form_order(request, number)
        parent_key = request.GET.get("parent", "order")
        instance = (_new_task(order, parent_key) if pk is None
                    else get_object_or_404(order.tasks, pk=pk))
        new_run = pk is None and request.GET.get("kind") == TaskKind.RUN
        if new_run and instance.stage_id is None:
            raise Http404
        parent = instance.stage or instance.parent
        title = (_("Edit") if pk is not None else
                 _("New run") if new_run else _("New task"))
        context = _dialog_context(
            order, title, parent.label if parent else _("Order level"))
        context["add_another"] = pk is None
        context["task"] = instance
        data = request.POST if request.method == "POST" else None
        form = TaskForm(data, instance=instance, new_run=new_run)
        checks = checklist_formset(instance, data)
        context["checks"] = checks
        if data is not None:
            valid_form = form.is_valid()
            valid_checks = checks.is_valid()
            if valid_form and valid_checks:
                instance._history_user = request.user
                form.save()
                if pk is None and instance.kind == TaskKind.ANALYTICS:
                    add_analytics_checks(
                        instance, form.cleaned_data["analytics_checks"],
                        request.user)
                save_checklist(checks, request.user)
                message = _("Task saved.")
                if pk is None and data.get("again") == "1":
                    if not for_dialog(request):
                        messages.success(request, message)
                        return redirect(request.get_full_path())
                    fresh = _new_task(order, parent_key)
                    fresh_context = {
                        **context, "task": fresh,
                        "checks": checklist_formset(fresh),
                    }
                    return saved_again(
                        request, message,
                        lambda: render_form(
                            request, TaskForm(instance=fresh, new_run=new_run),
                            fresh_context, WORK_FORM),
                        instance, created=True)
                return saved(request, message, context["cancel"], instance,
                             created=pk is None)
    return render_form(request, form, context, WORK_FORM)


@form_view
def task_delete(request: HttpRequest, number: str, pk: int) -> HttpResponse:
    """Delete a task and its children, or refuse a run with recorded work."""
    with transaction.atomic():
        order = _form_order(request, number)
        task = get_object_or_404(order.tasks, pk=pk)
        context = _dialog_context(order, _("Delete task"), task.label)
        if (task.kind == TaskKind.RUN
                and (task.journal_entry_id or task.batches.exists()
                     or task.withdrawals.exists())):
            context["refusal"] = _("A run with recorded work cannot be "
                                   "deleted.")
            return render_form(request, Form(), context,
                               "tasks/closing_form.html")
        if request.method == "POST":
            task._history_user = request.user
            task.delete()
            return saved(request, _("Task deleted."), context["cancel"])
    context["delete_task"] = True
    return render_form(request, Form(), context, WORK_FORM)


@form_view
def stage_checklist(request: HttpRequest, number: str,
                    pk: int) -> HttpResponse:
    """Show or save the checklist of one of NUMBER's stages."""
    with transaction.atomic():
        order = _form_order(request, number)
        stage = get_object_or_404(order.stages, pk=pk)
        context = _dialog_context(order, _("Checklist"), stage.label)
        data = request.POST if request.method == "POST" else None
        checks = checklist_formset(stage, data)
        if data is not None and checks.is_valid():
            save_checklist(checks, request.user)
            return saved(request, _("Checklist saved."), context["cancel"])
    return render_form(request, Form(), {**context, "checks": checks},
                       WORK_FORM)
