from django.urls import path

from users import views

app_name = "auth"

urlpatterns = [
    path("login", views.login, name="login"),
    path("2fa", views.verify_2fa_code, name="verify_2fa"),
    path("logout", views.logout, name="logout"),
    path("api/check-session", views.check_session, name="check_session"),
    path("api/change-password", views.change_password, name="change_password"),
    path("users", views.users_page, name="users_page"),
    path("api/users", views.users_collection, name="users_list"),
    path("api/users", views.users_collection, name="users_create"),
    path("api/users/<int:id>", views.user_detail, name="users_detail"),
    path("api/users/<int:id>/toggle-active", views.toggle_active, name="users_toggle"),
    path("api/users/<int:id>/phone", views.update_phone, name="users_phone"),
]
