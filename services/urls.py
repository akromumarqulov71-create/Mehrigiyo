from django.urls import path

from services import views

app_name = "services"

urlpatterns = [
    path("services", views.page, name="page"),
    path("api/services", views.services_api, name="list"),
    path("api/services", views.services_api, name="create"),
    path("api/services/<int:id>", views.service_api, name="detail"),
    path("api/services/<int:id>", views.service_api, name="update"),
    path("api/services/<int:id>", views.service_api, name="delete"),
]
