from django.urls import path

from core.decorators import api_dispatch
from lab import views

app_name = "lab"

urlpatterns = [
    path("lab", views.page, name="page"),
    path("api/lab/orders", api_dispatch({"GET": views.list_orders, "POST": views.create_order}), name="orders"),
    path("api/lab/tests", api_dispatch({"GET": views.list_tests, "POST": views.create_test}), name="tests"),
    path("api/lab/orders/<int:id>/results", views.add_results, name="results"),
    path("api/lab/orders/<int:id>/deliver", views.deliver_results, name="deliver"),
    path("api/lab/orders/<int:id>/pdf", views.order_pdf, name="order_pdf"),
    path("api/lab/patient/<patient_id>", views.patient_results, name="patient_results"),
]
