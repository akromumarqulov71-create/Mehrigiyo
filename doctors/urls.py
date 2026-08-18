from django.urls import path

from core.decorators import api_dispatch
from doctors import views

app_name = "doctors"

urlpatterns = [
    path("doctors", views.page, name="page"),
    path("api/doctors", api_dispatch({"GET": views.list_doctors, "POST": views.create_doctor}), name="list"),
    path("api/doctors/<int:id>", views.get_doctor, name="detail"),
    path("api/doctors/<int:id>", views.update_doctor, name="update"),
    path("api/doctors/<int:id>", views.delete_doctor, name="delete"),
    path("api/doctors/<int:id>/schedules", views.get_schedules, name="schedules"),
    path("api/doctors/<int:id>/schedules", views.update_schedules, name="schedules_update"),
]
