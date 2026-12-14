"""The order tracker's URLs, below /orders/."""

from django.urls import path

from tasks import task_views, views

urlpatterns = [
    path("", views.order_list, name="order_list"),
    path("new/", views.order_new, name="order_new"),
    path("<str:number>/", views.order_page, name="order"),
    path("<str:number>/detail/", views.order_detail, name="order_detail"),
    path("<str:number>/edit/", views.order_edit, name="order_edit"),
    path("<str:number>/cancel/confirm/", views.order_confirm,
         {"action": "cancel"}, name="order_cancel_confirm"),
    path("<str:number>/fail/confirm/", views.order_confirm, {"action": "fail"},
         name="order_fail_confirm"),
    path("<str:number>/stages/add/", views.stage_add, name="stage_add"),
    path("<str:number>/stages/entries/", views.stage_entries,
         name="stage_entries"),
    path("<str:number>/stages/<int:pk>/up/", views.stage_arrange,
         {"action": "up"}, name="stage_up"),
    path("<str:number>/stages/<int:pk>/down/", views.stage_arrange,
         {"action": "down"}, name="stage_down"),
    path("<str:number>/stages/<int:pk>/remove/", views.stage_arrange,
         {"action": "remove"}, name="stage_remove"),
    path("<str:number>/stages/<int:pk>/checklist/",
         task_views.stage_checklist, name="stage_checklist"),
    path("<str:number>/stages/<int:pk>/<str:action>/",
         task_views.work_action, {"stage": True}, name="stage_action"),
    path("<str:number>/tasks/new/", task_views.task_form,
         name="task_new"),
    path("<str:number>/tasks/<int:pk>/edit/", task_views.task_form,
         name="task_edit"),
    path("<str:number>/tasks/<int:pk>/delete/",
         task_views.task_delete, name="task_delete"),
    path("<str:number>/tasks/<int:pk>/journal/", views.run_journal,
         name="run_journal"),
    path("<str:number>/tasks/<int:pk>/<str:action>/",
         task_views.work_action, name="task_action"),
    path("<str:number>/checks/<int:pk>/toggle/", task_views.check_toggle,
         name="check_toggle"),
    path("<str:number>/<str:action>/", views.order_action,
         name="order_action"),
]
