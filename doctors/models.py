from django.conf import settings
from django.db import models


class Doctor(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="doctor_profile")
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100)
    department = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True, default="")
    photo = models.CharField(max_length=256, blank=True, default="")
    bio = models.TextField(blank=True, default="")
    consultation_price = models.FloatField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "doctors"

    def __str__(self):
        return f"{self.last_name} {self.first_name}"

    @property
    def full_name(self):
        return f"{self.last_name} {self.first_name}"

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "full_name": self.full_name,
            "specialization": self.specialization,
            "department": self.department,
            "phone": self.phone,
            "photo": self.photo,
            "bio": self.bio,
            "consultation_price": self.consultation_price,
            "is_active": self.is_active,
            "schedules": [s.to_dict() for s in self.schedules.all()],
        }


class DoctorSchedule(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name="schedules")
    day_of_week = models.IntegerField()
    start_time = models.CharField(max_length=5, default="08:00")
    end_time = models.CharField(max_length=5, default="18:00")
    break_start = models.CharField(max_length=5, default="13:00")
    break_end = models.CharField(max_length=5, default="14:00")
    max_patients = models.IntegerField(default=30)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "doctor_schedules"

    def to_dict(self):
        return {
            "id": self.id,
            "doctor_id": self.doctor_id,
            "day_of_week": self.day_of_week,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "break_start": self.break_start,
            "break_end": self.break_end,
            "max_patients": self.max_patients,
            "is_active": self.is_active,
        }
