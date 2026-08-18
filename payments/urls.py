from django.urls import path

from payments import views

app_name = "payments"

urlpatterns = [
    path("payments", views.page, name="page"),
    path("api/payments", views.api_payments, name="list"),
    path("api/payments", views.api_payments, name="create"),
    path("api/payments/<int:id>/refund", views.refund_payment, name="refund"),
    path("api/receipt/<int:payment_id>", views.receipt, name="receipt"),
    path("api/qr/<str:patient_id>", views.qr, name="qr"),
]
