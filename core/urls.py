from django.urls import path

from core import views

app_name = "main"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("api/dashboard/data", views.dashboard_data, name="dashboard_data"),
    path("api/dashboard/summary", views.dashboard_summary, name="dashboard_summary"),
    path("api/dashboard/doctor-summary", views.doctor_daily_summary, name="doctor_summary"),
    path("api/v1/patient/<str:patient_id>", views.api_patient, name="api_patient"),
    path("api/v1/queue/today", views.api_today_queue, name="api_today_queue"),
    path("api/v1/doctors", views.api_doctors, name="api_doctors"),
    path("api/v1/services", views.api_services, name="api_services"),
    path("api/v1/search/patient", views.api_search_patient, name="api_search_patient"),
    path("api/v1/stats/overview", views.api_stats, name="api_stats"),
]
