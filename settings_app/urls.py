from django.urls import path

from settings_app import views

app_name = "settings_app"

urlpatterns = [
    path("settings", views.settings_page, name="page"),
    path("api/settings", views.settings_dispatch, name="get"),
    path("api/settings", views.settings_dispatch, name="update"),
    path("api/settings/logo", views.logo_dispatch, name="logo_upload"),
    path("api/settings/logo", views.logo_dispatch, name="logo_remove"),
]
