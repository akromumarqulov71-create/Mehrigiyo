from django.urls import path

from finance import views

app_name = "finance"

urlpatterns = [
    path("finance", views.finance_page, name="page"),
    path("api/finance/summary", views.finance_summary, name="summary"),
    path("api/finance/chart", views.finance_chart, name="chart"),
    path("api/finance/top-services", views.top_services, name="top_services"),
    path("api/finance/top-doctors", views.top_doctors, name="top_doctors"),
]
