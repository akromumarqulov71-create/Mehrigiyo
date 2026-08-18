from django.urls import path

from notifications import views

app_name = "notifications"

urlpatterns = [
    path("api/notifications", views.notifications_dispatch, name="list"),
    path("api/notifications", views.notifications_dispatch, name="create"),
    path("api/notifications/<int:id>/read", views.mark_read, name="read"),
    path("api/notifications/read-all", views.mark_all_read, name="read_all"),
    path("api/notifications/<int:id>", views.delete_notification, name="delete"),
]
