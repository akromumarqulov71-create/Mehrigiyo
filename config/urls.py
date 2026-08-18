from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static

from core import views as core_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("", include("users.urls")),
    path("", include("doctors.urls")),
    path("", include("expenses.urls")),
    path("", include("finance.urls")),
    path("", include("lab.urls")),
    path("", include("patients.urls")),
    path("", include("payments.urls")),
    path("", include("pharmacy.urls")),
    path("", include("queues.urls")),
    path("", include("services.urls")),
    path("", include("settings_app.urls")),
    path("", include("audit.urls")),
    path("", include("archive.urls")),
    path("", include("backup.urls")),
    path("", include("medical.urls")),
    path("", include("notifications.urls")),
    path("", include("reports.urls")),
    path("api/v1/health", core_views.health, name="health"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
