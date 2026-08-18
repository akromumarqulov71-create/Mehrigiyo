from django.urls import path

from core.decorators import api_dispatch
from pharmacy import views

app_name = "pharmacy"

urlpatterns = [
    path("pharmacy", views.page, name="page"),
    path("api/pharmacy/low-stock", views.low_stock, name="low_stock"),
    path("api/pharmacy/categories/<int:id>/medicines", views.category_medicines, name="category_medicines"),
    path("api/pharmacy/categories/<int:id>", views.update_category, name="update_category"),
    path("api/pharmacy/categories/<int:id>", views.delete_category, name="delete_category"),
    path("api/pharmacy/categories", api_dispatch({"GET": views.list_categories, "POST": views.create_category}), name="categories"),
    path("api/pharmacy/<int:id>", views.get_medicine, name="detail"),
    path("api/pharmacy/<int:id>", views.update_medicine, name="update"),
    path("api/pharmacy/<int:id>", views.delete_medicine, name="delete"),
    path("api/pharmacy", api_dispatch({"GET": views.list_medicines, "POST": views.create_medicine}), name="list"),
]
