from django.db import models


class Patient(models.Model):
    patient_id = models.CharField(max_length=10, unique=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True, default="")
    gender = models.CharField(max_length=10, default="erkak")
    birth_date = models.DateField(null=True, blank=True)
    phone = models.CharField(max_length=20)
    phone2 = models.CharField(max_length=20, blank=True, default="")
    address = models.TextField(blank=True, default="")
    passport = models.CharField(max_length=20, blank=True, default="")
    photo = models.CharField(max_length=256, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    blood_type = models.CharField(max_length=5, blank=True, default="")
    allergies = models.TextField(blank=True, default="")
    chronic_diseases = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "patients"

    def __str__(self):
        return f"{self.last_name} {self.first_name}"

    @classmethod
    def generate_patient_id(cls):
        last = cls.objects.order_by("-id").first()
        if last and last.patient_id.startswith("P-"):
            try:
                num = int(last.patient_id.split("-")[1]) + 1
                return f"P-{num:04d}"
            except (ValueError, IndexError):
                pass
        count = cls.objects.count()
        return f"P-{count + 1:04d}"

    def to_dict(self):
        return {
            "id": self.id,
            "patient_id": self.patient_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "middle_name": self.middle_name,
            "full_name": f"{self.last_name} {self.first_name} {self.middle_name}".strip(),
            "gender": self.gender,
            "birth_date": self.birth_date.isoformat() if self.birth_date else None,
            "phone": self.phone,
            "phone2": self.phone2,
            "address": self.address,
            "passport": self.passport,
            "photo": self.photo,
            "notes": self.notes,
            "blood_type": self.blood_type,
            "allergies": self.allergies,
            "chronic_diseases": self.chronic_diseases,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
