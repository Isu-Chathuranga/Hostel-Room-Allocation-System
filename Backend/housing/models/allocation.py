# housing/models/allocation.py
from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class Allocation(models.Model):
    student = models.ForeignKey("housing.Student", on_delete=models.PROTECT,
                                related_name="allocations")
    room = models.ForeignKey("housing.Room", on_delete=models.PROTECT,
                             related_name="allocations")
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    assigned_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   related_name="housing_starts")
    ended_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                related_name="housing_ends", null=True, blank=True)
    end_reason = models.CharField(max_length=12, null=True, blank=True,
                                 choices=[("transfer", "Transfer"), ("checkout", "Checkout")])

    class Meta:
        ordering = ["-started_at", "-pk"]
        constraints = [
            models.UniqueConstraint(fields=["student"], condition=Q(ended_at__isnull=True),
                                    name="one_open_stay_per_student"),
            models.CheckConstraint(
                condition=(
                    Q(ended_at__isnull=True, ended_by__isnull=True, end_reason__isnull=True)
                    | Q(ended_at__isnull=False, ended_at__gte=F("started_at"),
                        ended_by__isnull=False, end_reason__isnull=False,
                        end_reason__in=["transfer", "checkout"])
                ), name="valid_stay_end"),
        ]
        indexes = [
            models.Index(fields=["room", "ended_at"]),
            models.Index(fields=["student", "-started_at"]),
        ]

    def __str__(self):
        return f"{self.student.student_no} · {self.room} ({'active' if self.ended_at is None else 'ended'})"
