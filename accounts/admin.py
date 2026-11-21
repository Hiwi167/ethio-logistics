
from django.contrib import admin
from .models import Business


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "owner",
        "phone",
        "address",
        "created_at",
    )

    search_fields = ("name", "owner__username")
