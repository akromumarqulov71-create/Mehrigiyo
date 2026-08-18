from django.db import models


class LabTest(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    normal_range = models.CharField(max_length=100, blank=True, default="")
    unit = models.CharField(max_length=50, blank=True, default="")
    price = models.FloatField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "lab_tests"

    def __str__(self):
        return self.name

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "normal_range": self.normal_range,
            "unit": self.unit,
            "price": self.price,
            "is_active": self.is_active,
        }


class LabOrder(models.Model):
    STATUS_CHOICES = (
        ("kutilmoqda", "Kutilmoqda"),
        ("tayyorlandi", "Tayyorlandi"),
        ("berildi", "Berildi"),
    )
    patient = models.ForeignKey("patients.Patient", on_delete=models.CASCADE, related_name="lab_orders")
    doctor = models.ForeignKey("doctors.Doctor", on_delete=models.SET_NULL, null=True, blank=True, related_name="lab_orders")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="kutilmoqda")
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    result_file = models.CharField(max_length=256, blank=True, default="")

    class Meta:
        db_table = "lab_orders"

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "patient": self.patient.to_dict() if self.patient_id else None,
            "doctor_id": self.doctor_id,
            "doctor": self.doctor.to_dict() if self.doctor_id else None,
            "status": self.status,
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "result_file": self.result_file,
            "results": [r.to_dict() for r in self.results.all()],
        }


class LabResult(models.Model):
    order = models.ForeignKey(LabOrder, on_delete=models.CASCADE, related_name="results")
    test = models.ForeignKey(LabTest, on_delete=models.CASCADE, related_name="results")
    value = models.CharField(max_length=200, blank=True, default="")
    is_normal = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        db_table = "lab_results"

    def to_dict(self):
        return {
            "id": self.id,
            "order_id": self.order_id,
            "test_id": self.test_id,
            "test": self.test.to_dict() if self.test_id else None,
            "value": self.value,
            "is_normal": self.is_normal,
            "notes": self.notes,
        }
