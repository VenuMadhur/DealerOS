from django.contrib import admin
from .models import Location, SystemARecord, SystemBEntry


@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("location_id", "org_id", "name")
    search_fields = ("location_id", "org_id", "name")
    list_filter = ("org_id",)


@admin.register(SystemARecord)
class SystemARecordAdmin(admin.ModelAdmin):
    list_display = ("record_id", "location", "event_date", "total_value", "state")
    search_fields = ("record_id", "category_code", "actor_id")
    list_filter = ("state", "location__org_id")


@admin.register(SystemBEntry)
class SystemBEntryAdmin(admin.ModelAdmin):
    list_display = ("entry_id", "record_ref", "location", "recorded_on", "value")
    search_fields = ("entry_id", "record_ref", "record_ref_raw", "label")
    list_filter = ("location__org_id",)
