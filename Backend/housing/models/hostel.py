from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone


class Hostel(models.Model):
    code = models.CharField(max_length=12)
    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["code", "pk"]
        constraints = [
            models.UniqueConstraint(Lower("code"), name="hostel_code_unique"),
            models.CheckConstraint(condition=~Q(code=""), name="hostel_code_nonblank"),
            models.CheckConstraint(condition=~Q(name=""), name="hostel_name_nonblank"),
        ]

    def save(self, *args, **kwargs):
        self.code = (self.code or "").strip().upper()
        self.name = (self.name or "").strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} · {self.name}"
