from django.urls import path

from queues import views

app_name = "queues"

urlpatterns = [
    path("queue/monitor", views.monitor, name="monitor"),
    path("api/queue/today", views.today, name="today"),
    path("api/queue/monitor-data", views.monitor_data, name="monitor_data"),
    path("api/queue/<int:id>/call", views.call_patient, name="call"),
    path("api/queue/<int:id>/finish", views.finish_patient, name="finish"),
    path("api/queue/<int:id>/cancel", views.cancel_queue, name="cancel"),
    path("queue", views.page, name="page"),
    path("api/queue", views.api_queue, name="list"),
    path("api/queue", views.api_queue, name="create"),
]
