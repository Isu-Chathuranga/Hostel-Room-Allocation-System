from django.contrib import admin

from housing.models import Allocation, Hostel, Room, Student
from housing.permissions import allows


class ReadOnlyHousingAdmin(admin.ModelAdmin):
    actions = None

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return bool(request.user and allows(request.user, "housing.read"))

    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]

    def get_queryset(self, request):
        return super().get_queryset(request)


@admin.register(Hostel)
class HostelAdmin(ReadOnlyHousingAdmin):
    list_display = ("code", "name", "created_at")
    search_fields = ("code", "name")


@admin.register(Room)
class RoomAdmin(ReadOnlyHousingAdmin):
    list_display = ("hostel", "number", "floor", "capacity", "is_open")
    list_filter = ("hostel", "floor", "is_open")
    search_fields = ("number",)


@admin.register(Student)
class StudentAdmin(ReadOnlyHousingAdmin):
    list_display = ("student_no", "full_name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("student_no", "full_name")


@admin.register(Allocation)
class AllocationAdmin(ReadOnlyHousingAdmin):
    list_display = ("student", "room", "started_at", "ended_at", "end_reason", "assigned_by")
    list_filter = ("end_reason",)
    search_fields = ("student__student_no", "student__full_name", "room__number")
    raw_id_fields = ("student", "room", "assigned_by", "ended_by")
