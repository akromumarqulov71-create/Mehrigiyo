from django.db import models


class MedicineCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")

    class Meta:
        db_table = "medicine_categories"

    def __str__(self):
        return self.name

    def to_dict(self):
        return {"id": self.id, "name": self.name, "description": self.description}


class Medicine(models.Model):
    name = models.CharField(max_length=200)
    manufacturer = models.CharField(max_length=200, blank=True, default="")
    series = models.CharField(max_length=100, blank=True, default="")
    expiry_date = models.DateField(null=True, blank=True)
    quantity = models.IntegerField(default=0)
    unit = models.CharField(max_length=20, default="dona")
    purchase_price = models.FloatField(default=0)
    selling_price = models.FloatField(default=0)
    min_quantity = models.IntegerField(default=10)
    category = models.ForeignKey(MedicineCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="medicines")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "medicines"

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "manufacturer": self.manufacturer,
            "series": self.series,
            "expiry_date": self.expiry_date.isoformat() if self.expiry_date else None,
            "quantity": self.quantity,
            "unit": self.unit,
            "purchase_price": self.purchase_price,
            "selling_price": self.selling_price,
            "min_quantity": self.min_quantity,
            "category_id": self.category_id,
            "category": self.category.to_dict() if self.category_id else None,
            "is_active": self.is_active,
            "is_low": self.quantity <= self.min_quantity,
        }
