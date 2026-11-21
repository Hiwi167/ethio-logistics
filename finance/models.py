
from django.db import models
from django.core.exceptions import ValidationError
from accounts.models import Business
from operations.models import Trip


class Expense(models.Model):

    CATEGORY_CHOICES = [
        ("fuel", "Fuel"),
        ("driver", "Driver Allowance"),
        ("road", "Road Fees"),
        ("maintenance", "Maintenance"),
        ("other", "Other"),
    ]

    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT
    )

    trip = models.ForeignKey(
        Trip,
        on_delete=models.PROTECT,
        related_name="expenses"
    )

    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    description = models.TextField(blank=True)

    expense_date = models.DateField()

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.trip_id and self.business_id:
            if self.trip.business_id != self.business_id:
                raise ValidationError(
                    "Trip and expense must belong to the same business."
                )

        if self.amount is not None and self.amount <= 0:
            raise ValidationError({
                "amount": "Expense amount must be positive."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.category} - {self.amount} ETB"


class Payment(models.Model):

    METHOD_CHOICES = [
        ("cash", "Cash"),
        ("bank", "Bank Transfer"),
        ("telebirr", "Telebirr"),
        ("other", "Other"),
    ]

    business = models.ForeignKey(
        Business,
        on_delete=models.PROTECT
    )

    trip = models.ForeignKey(
        Trip,
        on_delete=models.PROTECT,
        related_name="payments"
    )

    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2
    )

    payment_method = models.CharField(
        max_length=20,
        choices=METHOD_CHOICES
    )

    payment_date = models.DateField()

    reference_number = models.CharField(
        max_length=100,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        if self.trip_id and self.business_id:
            if self.trip.business_id != self.business_id:
                raise ValidationError(
                    "Trip and payment must belong to the same business."
                )

        if self.amount is not None and self.amount <= 0:
            raise ValidationError({
                "amount": "Payment amount must be positive."
            })

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"Payment {self.amount} ETB - Trip {self.trip_id}"
