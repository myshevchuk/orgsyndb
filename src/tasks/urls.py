"""The order tracker's URLs, below /orders/."""

from django.urls import path

from tasks.views import actions, lists, orders, outline, stages, work

urlpatterns = [
    path("", lists.order_list, name="order_list"),
    path("new/", orders.order_new, name="order_new"),
    path("<str:number>/", outline.order_page, name="order"),
    path("<str:number>/detail/", lists.order_detail, name="order_detail"),
    path("<str:number>/edit/", orders.order_edit, name="order_edit"),
    path("<str:number>/cancel/confirm/", actions.order_confirm,
         {"action": "cancel"}, name="order_cancel_confirm"),
    path("<str:number>/fail/confirm/", actions.order_confirm,
         {"action": "fail"}, name="order_fail_confirm"),
    path("<str:number>/stages/add/", stages.stage_add, name="stage_add"),
    path("<str:number>/stages/entries/", stages.stage_entries,
         name="stage_entries"),
    path("<str:number>/stages/<int:pk>/up/", stages.stage_arrange,
         {"action": "up"}, name="stage_up"),
    path("<str:number>/stages/<int:pk>/down/", stages.stage_arrange,
         {"action": "down"}, name="stage_down"),
    path("<str:number>/stages/<int:pk>/remove/", stages.stage_arrange,
         {"action": "remove"}, name="stage_remove"),
    path("<str:number>/stages/<int:pk>/checklist/",
         work.stage_checklist, name="stage_checklist"),
    path("<str:number>/stages/<int:pk>/<str:action>/",
         work.work_action, {"stage": True}, name="stage_action"),
    path("<str:number>/tasks/new/", work.task_form, name="task_new"),
    path("<str:number>/tasks/<int:pk>/edit/", work.task_form,
         name="task_edit"),
    path("<str:number>/tasks/<int:pk>/delete/", work.task_delete,
         name="task_delete"),
    path("<str:number>/tasks/<int:pk>/journal/", work.run_journal,
         name="run_journal"),
    path("<str:number>/tasks/<int:pk>/<str:action>/", work.work_action,
         name="task_action"),
    path("<str:number>/checks/<int:pk>/toggle/", work.check_toggle,
         name="check_toggle"),
    path("<str:number>/<str:action>/", actions.order_action,
         name="order_action"),
]
