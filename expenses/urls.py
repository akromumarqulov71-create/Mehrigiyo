from django.urls import path

from expenses import views

app_name = "expenses"

urlpatterns = [
    path("expenses", views.page, name="page"),
    path("api/expenses", views.expenses_api, name="list"),
    path("api/expenses", views.expenses_api, name="create"),
    path("api/expenses/categories", views.list_categories, name="categories"),
    path("api/expenses/<int:id>", views.expense_api, name="update"),
    path("api/expenses/<int:id>", views.expense_api, name="delete"),
]
