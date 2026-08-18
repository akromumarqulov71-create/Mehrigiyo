from django.urls import path

from reports import views

app_name = "reports"

urlpatterns = [
    path("reports", views.reports_page, name="page"),
    path("api/reports/daily", views.daily_report, name="daily"),
    path("api/reports/period", views.period_report, name="period"),
    path("api/reports/send-to-ega", views.send_daily_report_to_ega, name="send_to_ega"),
]
