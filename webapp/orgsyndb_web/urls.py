"""The application's URLs, all under /lab/."""

from django.contrib import admin
from django.urls import include, path

from inventory.views.maintenance import maintenance
from overview import views as overview

urlpatterns = [
    path("lab/", overview.overview, name="overview"),
    path("lab/summary/", overview.summary, name="summary"),
    path("lab/maintenance/", maintenance, name="maintenance"),
    path("lab/inventory/", include("inventory.urls")),
    path("lab/planning/", include("planning.urls")),
    path("lab/tasks/", include("tasks.urls")),
    path("lab/registry/", include("registry.urls")),
    path("lab/journal/", include("journal.urls")),
    path("lab/collection/", include("collection.urls")),
    path("lab/accounts/", include("accounts.urls")),
    path("lab/o/", include("accounts.oidc")),
    path("lab/admin/", admin.site.urls),
]
