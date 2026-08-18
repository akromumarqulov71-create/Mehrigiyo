from django.urls import path

from core.decorators import api_dispatch
from patients import views

app_name = "patients"

urlpatterns = [
    path("patients", views.page, name="page"),
    path("api/patients", api_dispatch({"GET": views.list_patients, "POST": views.create_patient}), name="list"),
    path("api/patients/<int:id>", views.patient_detail, name="detail"),
    path("api/patients/<int:id>", views.update_patient, name="update"),
    path("api/patients/<int:id>", views.delete_patient, name="delete"),
    path("api/patients/<patient_id>", views.get_patient, name="get"),
    path("api/patients/<patient_id>/check", views.check_patient, name="check"),
]
