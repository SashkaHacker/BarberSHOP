from django.contrib import admin

from .models import Appointment, Master, MasterWorkingHours, Service


@admin.register(Master)
class MasterAdmin(admin.ModelAdmin):
    list_display = ("name", "experience_years", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name",)


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "duration_minutes", "price", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "description")


@admin.register(MasterWorkingHours)
class MasterWorkingHoursAdmin(admin.ModelAdmin):
    list_display = ("master", "weekday", "start_time", "end_time", "slot_step_minutes", "is_active")
    list_filter = ("weekday", "master", "is_active")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("user", "master", "service", "start_at", "status", "location")
    list_filter = ("status", "master", "start_at", "location")
    search_fields = ("user__username", "user__email", "master__name", "service__title")
    ordering = ("-start_at",)
