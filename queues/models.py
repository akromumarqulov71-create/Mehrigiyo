from datetime import date
from django.db import models
from django.db.models import Count


class Queue(models.Model):
    STATUS_CHOICES = (
        ("kutmoqda", "Kutmoqda"),
        ("ichkarida", "Ichkarida"),
        ("tugallangan", "Tugallangan"),
        ("bekor_qilingan", "Bekor qilingan"),
    )
    PAYMENT_STATUS_CHOICES = (
        ("tolanmagan", "To'lanmagan"),
        ("tolangan", "To'langan"),
        ("qaytarildi", "Qaytarildi"),
    )

    queue_number = models.CharField(max_length=10)
    patient = models.ForeignKey("patients.Patient", on_delete=models.CASCADE, related_name="queues")
    doctor = models.ForeignKey("doctors.Doctor", on_delete=models.CASCADE, related_name="queues")
    service = models.ForeignKey("services.Service", on_delete=models.SET_NULL, null=True, blank=True, related_name="queues")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="kutmoqda")
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default="tolanmagan")
    queue_date = models.DateField(default=date.today)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True, default="")
    called_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    is_archived = models.BooleanField(default=False)
    archived_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "queues"

    @staticmethod
    def generate_queue_number(doctor_id, queue_date):
        count = Queue.objects.filter(doctor_id=doctor_id, queue_date=queue_date).count()
        return str(count + 1)

    def to_dict(self):
        return {
            "id": self.id,
            "queue_number": self.queue_number,
            "patient_id": self.patient_id,
            "patient": self.patient.to_dict() if self.patient_id else None,
            "doctor_id": self.doctor_id,
            "doctor": self.doctor.to_dict() if self.doctor_id else None,
            "service_id": self.service_id,
            "service": self.service.to_dict() if self.service_id else None,
            "status": self.status,
            "payment_status": self.payment_status,
            "queue_date": self.queue_date.isoformat() if self.queue_date else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "notes": self.notes,
            "called_at": self.called_at.isoformat() if self.called_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }
