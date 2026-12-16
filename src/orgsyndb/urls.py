"""The application's URLs, all from the site's root."""

from django.contrib import admin
from django.urls import include, path

from inventory.views.maintenance import maintenance
from overview import views as overview

urlpatterns = [
    path("", overview.overview, name="overview"),
    path("maintenance/", maintenance, name="maintenance"),
    path("inventory/", include("inventory.urls")),
    path("planning/", include("planning.urls")),
    path("orders/", include("tasks.urls")),
    path("", include("collection.urls")),
    path("registry/", include("registry.urls")),
    path("journal/", include("journal.urls")),
    path("accounts/", include("accounts.urls")),
    path("admin/", admin.site.urls),
]
