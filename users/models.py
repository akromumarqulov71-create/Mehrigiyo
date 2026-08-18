from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLES = (
        ("ega", "Tizim egasi"),
        ("admin", "Administrator"),
        ("registrator", "Registrator"),
        ("kassir", "Kassir"),
        ("doctor", "Shifokor"),
        ("lab", "Laborant"),
    )

    role = models.CharField(max_length=20, choices=ROLES, default="user")
    full_name = models.CharField(max_length=200, blank=True, default="")
    phone = models.CharField(max_length=20, blank=True, null=True)
    two_factor_secret = models.CharField(max_length=64, blank=True, null=True)
    two_factor_enabled = models.BooleanField(default=False)
    login_attempts = models.IntegerField(default=0)
    locked_until = models.DateTimeField(blank=True, null=True)

    @property
    def name(self):
        return self.full_name or (f"{self.first_name} {self.last_name}".strip()) or self.username

    def __str__(self):
        return self.username

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "full_name": self.full_name,
            "phone": self.phone or "",
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.date_joined.isoformat() if self.date_joined else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
            "two_factor_enabled": self.two_factor_enabled,
        }
