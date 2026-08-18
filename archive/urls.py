from django.urls import path

from archive import views

app_name = "archive"

urlpatterns = [
    path("archive", views.archive_page, name="page"),
    path("api/archive", views.list_archives, name="list"),
    path("api/archive/run", views.run_archive, name="run"),
    path("api/archive/stats", views.archive_stats, name="stats"),
]
