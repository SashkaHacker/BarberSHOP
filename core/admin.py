from django.contrib import admin

from .models import Location


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("title", "address", "phone", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title", "address", "phone")
