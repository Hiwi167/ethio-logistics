
from django.contrib import admin
from .models import Expense, Payment


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):

    list_display = (
        "trip",
        "business",
        "category",
        "amount",
        "expense_date",
    )

    list_filter = (
        "business",
        "category",
        "expense_date",
    )

    search_fields = (
        "trip__truck__plate_number",
        "description",
    )


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):

    list_display = (
        "trip",
        "business",
        "amount",
        "payment_method",
        "payment_date",
    )

    list_filter = (
        "business",
        "payment_method",
        "payment_date",
    )

    search_fields = (
        "trip__truck__plate_number",
        "reference_number",
    )
