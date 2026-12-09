"""The task tracker's URLs, below /tasks/."""

from django.urls import path

from tasks import subtask_views, views

urlpatterns = [
    path("", views.task_list, name="task_list"),
    path("new/", views.task_new, name="task_new"),
    path("steps/<int:step>/journal/", views.step_journal,
         name="step_journal"),
    path("<str:number>/", views.task_page, name="task"),
    path("<str:number>/detail/", views.task_detail, name="task_detail"),
    path("<str:number>/edit/", views.task_edit, name="task_edit"),
    path("<str:number>/fail/confirm/", views.task_fail_confirm,
         name="task_fail_confirm"),
    path("<str:number>/steps/<int:pk>/checklist/",
         subtask_views.step_checklist, name="step_checklist"),
    path("<str:number>/steps/<int:pk>/<str:action>/",
         subtask_views.work_action, {"stage": True}, name="stage_action"),
    path("<str:number>/subtasks/new/", subtask_views.subtask_form,
         name="subtask_new"),
    path("<str:number>/subtasks/<int:pk>/edit/", subtask_views.subtask_form,
         name="subtask_edit"),
    path("<str:number>/subtasks/<int:pk>/delete/",
         subtask_views.subtask_delete, name="subtask_delete"),
    path("<str:number>/subtasks/<int:pk>/<str:action>/",
         subtask_views.work_action, name="subtask_action"),
    path("<str:number>/checks/<int:pk>/toggle/", subtask_views.check_toggle,
         name="check_toggle"),
    path("<str:number>/<str:action>/", views.task_action,
         name="task_action"),
]
