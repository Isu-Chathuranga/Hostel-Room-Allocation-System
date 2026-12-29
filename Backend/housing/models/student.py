from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone


class Student(models.Model):
    student_no = models.CharField(max_length=32)
    full_name = models.CharField(max_length=140)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["student_no", "pk"]
        constraints = [
            models.UniqueConstraint(Lower("student_no"), name="student_no_unique"),
            models.CheckConstraint(condition=~Q(student_no=""), name="student_no_nonblank"),
            models.CheckConstraint(condition=~Q(full_name=""), name="student_name_nonblank"),
        ]

    def save(self, *args, **kwargs):
        self.student_no = (self.student_no or "").strip().upper()
        self.full_name = (self.full_name or "").strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student_no} · {self.full_name}"
