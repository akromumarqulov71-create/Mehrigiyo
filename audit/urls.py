from django.urls import path

from audit import views

app_name = "audit"

urlpatterns = [
    path("audit", views.audit_page, name="page"),
    path("api/audit", views.list_logs, name="list"),
]
