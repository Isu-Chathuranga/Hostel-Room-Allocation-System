from django.db import models
from django.db.models import F, Q
from django.db.models.functions import Lower


class Room(models.Model):
    hostel = models.ForeignKey("housing.Hostel", on_delete=models.PROTECT, related_name="rooms")
    number = models.CharField(max_length=12)
    floor = models.PositiveIntegerField()
    capacity = models.PositiveIntegerField()
    is_open = models.BooleanField(default=True)

    class Meta:
        ordering = ["hostel__code", "floor", "number", "pk"]
        constraints = [
            models.UniqueConstraint(Lower("number"), F("hostel"), name="room_number_per_hostel"),
            models.CheckConstraint(condition=~Q(number=""), name="room_number_nonblank"),
            models.CheckConstraint(condition=Q(capacity__gte=1), name="room_capacity_positive"),
        ]

    def save(self, *args, **kwargs):
        self.number = (self.number or "").strip()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.hostel.code} {self.number}"
