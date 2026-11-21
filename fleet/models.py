
from django.db import models
from accounts.models import Business


class Truck(models.Model):

    STATUS_CHOICES = [
        ("available", "Available"),
        ("on_trip", "On Trip"),
        ("maintenance", "Under Maintenance"),
    ]

    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name="trucks",
        null=True,
        blank=True,
    )

    plate_number = models.CharField(
        max_length=30,
        unique=True
    )

    truck_model = models.CharField(max_length=100)

    capacity_tons = models.DecimalField(
        max_digits=8,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="available"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.plate_number

class Driver(models.Model):

    STATUS_CHOICES = [
        ("available", "Available"),
        ("on_trip", "On Trip"),
        ("inactive", "Inactive"),
    ]

    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name="drivers"
    )

    full_name = models.CharField(max_length=150)

    phone = models.CharField(max_length=20)

    license_number = models.CharField(max_length=50)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="available"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name
