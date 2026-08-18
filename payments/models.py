from django.conf import settings
from django.db import models


class Payment(models.Model):
    METHOD_CHOICES = (
        ("naqd", "Naqd"),
        ("uzcard", "UzCard"),
        ("humo", "Humo"),
        ("click", "Click"),
        ("payme", "Payme"),
        ("bank", "Bank"),
    )

    patient = models.ForeignKey("patients.Patient", on_delete=models.CASCADE, related_name="payments")
    queue = models.ForeignKey("queues.Queue", on_delete=models.SET_NULL, null=True, blank=True, related_name="payments")
    amount = models.FloatField()
    payment_method = models.CharField(max_length=20, choices=METHOD_CHOICES, default="naqd")
    status = models.CharField(max_length=20, default="tolangan")
    description = models.TextField(blank=True, default="")
    receipt_number = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="payments_made")
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payments"

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "patient": self.patient.to_dict() if self.patient_id else None,
            "queue_id": self.queue_id,
            "amount": self.amount,
            "payment_method": self.payment_method,
            "status": self.status,
            "description": self.description,
            "receipt_number": self.receipt_number,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "created_by": self.created_by_id,
        }
