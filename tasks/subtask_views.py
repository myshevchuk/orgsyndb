"""Task work forms and POST actions."""

from typing import Any

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.forms import Form
from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_http_methods, require_POST

from orgsyndb_web.dialogs import form_view, for_dialog, render_form, saved
from orgsyndb_web.dialogs import saved_again
from tasks.models import ChecklistItem, Subtask, SubtaskKind, Task, TaskStep
from tasks.subtask_forms import SubtaskForm, checklist_formset, save_checklist
from tasks.subtasks import (WORK_ACTIONS, add_analytics_checks, editable,
                            stage_actions, subtask_actions)
from tasks.views import outline_context

WORK_FORM = "tasks/work_form.html"


def _action_response(request: HttpRequest, task: Task,
                     applied: bool) -> HttpResponse:
    """Return the refreshed outline or redirect to the task page."""
    if not applied:
        messages.error(request, _("This action is unavailable for this work."))
    if request.headers.get("HX-Request") == "true":
        return render(request, "tasks/page.html#outline", {
            **outline_context(request, task),
            "outline_messages": True,
        })
    return redirect("task", number=task.number)


def _locked_task(number: str) -> Task:
    """Return the locked task or raise Http404 for an unknown number."""
    return get_object_or_404(Task.objects.select_for_update(), number=number)


@login_required
@require_POST
def work_action(request: HttpRequest, number: str, pk: int, action: str,
                *, stage: bool = False) -> HttpResponse:
    """Apply a permitted stage or subtask action to a task's own record."""
    if action not in WORK_ACTIONS:
        raise Http404
    with transaction.atomic():
        task = _locked_task(number)
        if stage:
            steps = list(task.steps.all())
            work = next((step for step in steps if step.pk == pk), None)
            if work is None:
                raise Http404
            allowed = stage_actions(task, steps).get(pk, [])
        else:
            work = get_object_or_404(task.subtasks, pk=pk)
            allowed = subtask_actions(task, work)
        applied = action in allowed
        if applied:
            work.change_status(WORK_ACTIONS[action][0], timezone.localdate(),
                               request.user)
    return _action_response(request, task, applied)


@login_required
@require_POST
def check_toggle(request: HttpRequest, number: str, pk: int) -> HttpResponse:
    """Toggle a check of NUMBER and refresh or redirect to its outline."""
    with transaction.atomic():
        task = _locked_task(number)
        scope = Q(step__task=task) | Q(subtask__task=task)
        check = get_object_or_404(ChecklistItem.objects.filter(scope), pk=pk)
        applied = editable(task)
        if applied:
            check.toggle(timezone.localdate(), request.user)
    return _action_response(request, task, applied)


def _form_task(request: HttpRequest, number: str) -> Task:
    """Return a task that permits work edits, locking it for a POST."""
    task = (_locked_task(number) if request.method == "POST"
            else get_object_or_404(Task, number=number))
    if not editable(task):
        raise PermissionDenied
    return task


def _new_subtask(task: Task, parent: str) -> Subtask:
    """Return a new subtask for PARENT or raise Http404."""
    if parent == "task":
        return Subtask(task=task)
    kind, _, key = parent.partition("-")
    if not key.isascii() or not key.isdecimal() or len(key) > 19:
        raise Http404
    if kind == "step":
        return Subtask(task=task, step=get_object_or_404(task.steps, pk=key))
    if kind == "subtask":
        return Subtask(task=task, parent=get_object_or_404(
            task.subtasks, pk=key, step=None, parent=None))
    raise Http404


def _dialog_context(task: Task, title: str, parent: str = ""
                    ) -> dict[str, Any]:
    """Return the heading, parent context and closing link for a dialog."""
    return {
        "title": title,
        "context_line": f"{task.number} / {parent}" if parent else task.number,
        "cancel": reverse("task", args=[task.number]),
    }


@form_view
@require_http_methods(["GET", "POST"])
def subtask_form(request: HttpRequest, number: str,
                 pk: int | None = None) -> HttpResponse:
    """Show, create or edit a subtask and its checklist in one dialog."""
    with transaction.atomic():
        task = _form_task(request, number)
        parent_key = request.GET.get("parent", "task")
        instance = (_new_subtask(task, parent_key) if pk is None
                    else get_object_or_404(task.subtasks, pk=pk))
        parent = instance.step or instance.parent
        context = _dialog_context(
            task, _("New subtask") if pk is None else _("Edit"),
            parent.label if parent else _("Task level"))
        context["add_another"] = pk is None
        context["subtask"] = instance
        data = request.POST if request.method == "POST" else None
        form = SubtaskForm(data, instance=instance)
        checks = checklist_formset(instance, data)
        context["checks"] = checks
        if data is not None:
            valid_form = form.is_valid()
            valid_checks = checks.is_valid()
            if valid_form and valid_checks:
                instance._history_user = request.user
                form.save()
                if pk is None and instance.kind == SubtaskKind.ANALYTICS:
                    add_analytics_checks(
                        instance, form.cleaned_data["analytics_checks"],
                        request.user)
                save_checklist(checks, request.user)
                message = _("Subtask saved.")
                if pk is None and data.get("again") == "1":
                    if not for_dialog(request):
                        messages.success(request, message)
                        return redirect(request.get_full_path())
                    fresh = _new_subtask(task, parent_key)
                    fresh_context = {
                        **context, "subtask": fresh,
                        "checks": checklist_formset(fresh),
                    }
                    return saved_again(
                        request, message,
                        lambda: render_form(
                            request, SubtaskForm(instance=fresh),
                            fresh_context, WORK_FORM),
                        instance, created=True)
                return saved(request, message, context["cancel"], instance,
                             created=pk is None)
    return render_form(request, form, context, WORK_FORM)


@form_view
@require_http_methods(["GET", "POST"])
def subtask_delete(request: HttpRequest, number: str, pk: int) -> HttpResponse:
    """Confirm and delete a subtask with its checks and child subtasks."""
    with transaction.atomic():
        task = _form_task(request, number)
        subtask = get_object_or_404(task.subtasks, pk=pk)
        context = _dialog_context(task, _("Delete subtask"), subtask.label)
        if request.method == "POST":
            subtask.delete()
            return saved(request, _("Subtask deleted."), context["cancel"])
    context["delete_subtask"] = True
    return render_form(request, Form(), context, WORK_FORM)


@form_view
@require_http_methods(["GET", "POST"])
def step_checklist(request: HttpRequest, number: str, pk: int) -> HttpResponse:
    """Show or save the checklist of one of NUMBER's stages."""
    with transaction.atomic():
        task = _form_task(request, number)
        step = get_object_or_404(task.steps, pk=pk)
        context = _dialog_context(task, _("Checklist"), step.label)
        data = request.POST if request.method == "POST" else None
        checks = checklist_formset(step, data)
        if data is not None and checks.is_valid():
            save_checklist(checks, request.user)
            return saved(request, _("Checklist saved."), context["cancel"])
    return render_form(request, Form(), {**context, "checks": checks},
                       WORK_FORM)
