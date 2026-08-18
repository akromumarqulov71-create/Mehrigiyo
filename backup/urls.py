from django.urls import path

from backup import views

app_name = "backup"

urlpatterns = [
    path("backup", views.backup_page, name="page"),
    path("api/backup/create", views.create, name="create"),
    path("api/backup/create-full", views.create_full, name="create_full"),
    path("api/backup/download/<path:filename>", views.download, name="download"),
    path("api/backup/list", views.backup_list, name="list"),
    path("api/backup/restore", views.restore, name="restore"),
    path("api/backup/delete", views.delete_backup, name="delete"),
]
