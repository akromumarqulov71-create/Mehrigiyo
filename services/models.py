from django.db import models


class Service(models.Model):
    name = models.CharField(max_length=100)
    department = models.CharField(max_length=100)
    price = models.FloatField(default=0)
    duration = models.IntegerField(default=30)
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "services"

    def __str__(self):
        return self.name

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "department": self.department,
            "price": self.price,
            "duration": self.duration,
            "description": self.description,
            "is_active": self.is_active,
        }
