
from django import forms
from .models import Trip
from fleet.models import Truck, Driver
from .models import Broker, Customer


class TripForm(forms.ModelForm):

    class Meta:
        model = Trip

        fields = [
            "truck",
            "driver",
            "broker",
            "customer",
            "origin",
            "destination",
            "cargo_description",
            "cargo_weight_tons",
            "agreed_price",
            "broker_commission",
            "departure_date",
            "delivery_date",
            "status",
        ]

        widgets = {
            "departure_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d"
            ),
            "delivery_date": forms.DateInput(
                attrs={"type": "date"},
                format="%Y-%m-%d"
            ),
        }

    def __init__(self, *args, business, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["truck"].queryset = (
            Truck.objects.filter(business=business)
        )

        self.fields["driver"].queryset = (
            Driver.objects.filter(business=business)
        )

        self.fields["broker"].queryset = (
            Broker.objects.filter(business=business)
        )

        self.fields["customer"].queryset = (
            Customer.objects.filter(business=business)
        )

        self.fields["agreed_price"].widget.attrs.update({
            "min": "0",
            "step": "0.01",
        })

        self.fields["broker_commission"].widget.attrs.update({
            "min": "0",
            "step": "0.01",
        })

        self.fields["cargo_weight_tons"].widget.attrs.update({
            "min": "0.01",
            "step": "0.01",
        })
