from django.conf import settings
from django.db import models


class Archive(models.Model):
    source_type = models.CharField(max_length=20)
    source_id = models.IntegerField()
    data_json = models.TextField()
    archive_reason = models.CharField(max_length=50, default="avtomatik")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    archived_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "archives"

    def to_dict(self):
        return {
            "id": self.id,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "data_json": self.data_json,
            "archive_reason": self.archive_reason,
            "created_by": self.created_by_id,
            "archived_at": self.archived_at.isoformat() if self.archived_at else None,
        }
