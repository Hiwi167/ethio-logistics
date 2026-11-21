
from django import forms
from .models import Truck


class TruckForm(forms.ModelForm):

    class Meta:
        model = Truck

        fields = [
            "plate_number",
            "truck_model",
            "capacity_tons",
            "status",
        ]

        widgets = {
            "plate_number": forms.TextInput(
                attrs={"placeholder": "ET-03-A12345"}
            ),
            "truck_model": forms.TextInput(
                attrs={"placeholder": "Sinotruk HOWO"}
            ),
            "capacity_tons": forms.NumberInput(
                attrs={"step": "0.01", "min": "0.01"}
            ),
        }

    def clean_capacity_tons(self):
        capacity = self.cleaned_data["capacity_tons"]

        if capacity <= 0:
            raise forms.ValidationError(
                "Truck capacity must be greater than zero."
            )

        return capacity

from .models import Driver


class DriverForm(forms.ModelForm):
    class Meta:
        model = Driver

        fields = [
            "full_name",
            "phone",
            "license_number",
            "status",
        ]

        widgets = {
            "full_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter driver's full name",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter phone number",
                }
            ),
            "license_number": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Enter license number",
                }
            ),
            "status": forms.Select(
                attrs={"class": "form-control"}
            ),
        }
