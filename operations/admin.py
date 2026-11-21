
from django.contrib import admin
from .models import Broker, Customer


@admin.register(Broker)
class BrokerAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "company_name",
        "phone",
        "business",
    )

    search_fields = (
        "full_name",
        "company_name",
        "phone",
    )

    list_filter = ("business",)


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "phone",
        "address",
        "business",
    )

    search_fields = (
        "name",
        "phone",
        "address",
    )

    list_filter = ("business",)

from .models import Trip


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "business",
        "truck",
        "driver",
        "origin",
        "destination",
        "agreed_price",
        "status",
    )

    list_filter = (
        "business",
        "status",
        "departure_date",
    )

    search_fields = (
        "truck__plate_number",
        "origin",
        "destination",
        "customer__name",
    )

    def save_model(self, request, obj, form, change):
        obj.full_clean()
        super().save_model(request, obj, form, change)
