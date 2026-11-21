
from django import forms
from .models import Expense, Payment
from operations.models import Trip


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = [
            "trip",
            "category",
            "amount",
            "description",
            "expense_date",
        ]

        widgets = {
            "expense_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d"
            ),
            "amount": forms.NumberInput(
                attrs={"min": "0.01", "step": "0.01"}
            ),
        }

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["trip"].queryset = Trip.objects.filter(
            business=business
        )


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = [
            "trip",
            "amount",
            "payment_method",
            "payment_date",
            "reference_number",
        ]

        widgets = {
            "payment_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d"
            ),
            "amount": forms.NumberInput(
                attrs={"min": "0.01", "step": "0.01"}
            ),
        }

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["trip"].queryset = Trip.objects.filter(
            business=business
        )
