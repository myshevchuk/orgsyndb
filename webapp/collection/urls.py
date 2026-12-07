"""Addresses of the procedure and sequence pages and forms."""

from django.urls import path

from collection import views

app_name = "collection"

urlpatterns = [
    path("procedures/", views.catalogue, name="catalogue"),
    path("procedures/new/", views.procedure_new, name="procedure_new"),
    path("procedures/<str:key>/", views.procedure_page, name="procedure"),
    path("procedures/<str:key>/draft/", views.procedure_page,
         {"mode": "draft"}, name="draft"),
    path("procedures/<str:key>/draft/new/", views.draft_new, name="draft_new"),
    path("procedures/<str:key>/revisions/<int:number>/", views.procedure_page,
         {"mode": "revision"}, name="revision"),
    path("procedures/<str:key>/revisions/<int:number>/sections/<str:section>/",
         views.draft_edit, {"part": "section"}, name="section"),
    path("procedures/<str:key>/revisions/<int:number>/details/",
         views.draft_edit, {"part": "details"}, name="details"),
    path("procedures/<str:key>/revisions/<int:number>/authors/",
         views.draft_edit, {"part": "authors"}, name="authors"),
    path("procedures/<str:key>/revisions/<int:number>/reagents/",
         views.draft_edit, {"part": "reagents"}, name="reagents"),
    path("procedures/<str:key>/revisions/<int:number>/check/",
         views.check, name="check"),
    path("procedures/<str:key>/classification/", views.classification,
         name="classification"),
    path("procedures/<str:key>/entries/new/", views.scope_edit,
         name="entry_new"),
    path("procedures/<str:key>/entries/<int:entry_id>/", views.scope_edit,
         name="entry_edit"),
    path("procedures/<str:key>/entries/<int:entry_id>/withdraw/",
         views.withdraw, {"kind": "procedure"}, name="entry_withdraw"),
    path("procedures/<str:key>/withdraw/", views.withdraw,
         {"kind": "procedure"}, name="procedure_withdraw"),
    path("procedures/<str:key>/restore/", views.restore,
         {"kind": "procedure"}, name="procedure_restore"),
    path("sequences/new/", views.sequence_edit, name="sequence_new"),
    path("sequences/<str:key>/", views.sequence_page, name="sequence"),
    path("sequences/<str:key>/edit/", views.sequence_edit,
         name="sequence_edit"),
    path("sequences/<str:key>/steps/", views.sequence_steps,
         name="sequence_steps"),
    path("sequences/<str:key>/withdraw/", views.withdraw,
         {"kind": "sequence"}, name="sequence_withdraw"),
    path("sequences/<str:key>/restore/", views.restore,
         {"kind": "sequence"}, name="sequence_restore"),
]
