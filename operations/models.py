
from django.core.exceptions import ValidationError
from fleet.models import Truck, Driver
from django.db import models
from accounts.models import Business


class Broker(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name="brokers"
    )

    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    company_name = models.CharField(
        max_length=150,
        blank=True
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name


class Customer(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name="customers"
    )

    name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    address = models.CharField(
        max_length=200,
        blank=True
    )

    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Trip(models.Model):

    STATUS_CHOICES = [
        ("planned", "Planned"),
        ("loading", "Loading"),
        ("in_transit", "In Transit"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]

    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT,
        related_name="trips"
    )

    truck = models.ForeignKey(
        Truck,
        on_delete=models.PROTECT,
        related_name="trips"
    )

    driver = models.ForeignKey(
        Driver,
        on_delete=models.PROTECT,
        related_name="trips"
    )

    broker = models.ForeignKey(
        Broker,
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT
    )

    origin = models.CharField(max_length=150)
    destination = models.CharField(max_length=150)
    cargo_description = models.CharField(max_length=200)

    cargo_weight_tons = models.DecimalField(
        max_digits=8,
        decimal_places=2
    )

    agreed_price = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    broker_commission = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0
    )

    departure_date = models.DateField()
    delivery_date = models.DateField(
        null=True,
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="planned"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        for field in ("truck", "driver", "broker", "customer"):
            obj = getattr(self, field, None)
            if obj and obj.business_id != self.business_id:
                raise ValidationError({
                    field: "This record belongs to another business."
                })

        if self.agreed_price is not None and self.agreed_price < 0:
            raise ValidationError({
                "agreed_price": "Price cannot be negative."
            })

        if self.broker_commission is not None:
            if self.broker_commission < 0:
                raise ValidationError({
                    "broker_commission": "Commission cannot be negative."
                })

        if self.cargo_weight_tons is not None:
            if self.cargo_weight_tons <= 0:
                raise ValidationError({
                    "cargo_weight_tons": "Weight must be positive."
                })

        if (
            self.departure_date
            and self.delivery_date
            and self.delivery_date < self.departure_date
        ):
            raise ValidationError({
                "delivery_date": "Delivery cannot precede departure."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.truck} | {self.origin} to {self.destination}"
