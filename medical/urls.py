from django.urls import path

from medical import views

app_name = "medical"

urlpatterns = [
    path("medical/<str:patient_id>", views.medical_page, name="page"),
    path("api/medical/<str:patient_id>", views.get_records_by_patient, name="get"),
    path("api/medical/<int:id>", views.update_record_by_id, name="update"),
    path("api/medical", views.create_record, name="create"),
]
