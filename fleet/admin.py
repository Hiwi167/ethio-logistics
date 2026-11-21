
from django.contrib import admin
from .models import Truck


@admin.register(Truck)
class TruckAdmin(admin.ModelAdmin):

    list_display = (
        "plate_number",
        "business",
        "truck_model",
        "capacity_tons",
        "status",
    )

    list_filter = (
        "business",
        "status",
    )

    search_fields = (
        "plate_number",
        "truck_model",
        "business__name",
    )

from .models import Driver


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):

    list_display = (
        "full_name",
        "business",
        "phone",
        "license_number",
        "status",
    )

    list_filter = ("business", "status")

    search_fields = (
        "full_name",
        "phone",
        "license_number",
    )
