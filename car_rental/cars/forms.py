from django import forms

from accounts.forms import BootstrapFormMixin
from .models import Car, CarBrand, Review


class CarForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Car
        fields = (
            "brand",
            "model_name",
            "registration_number",
            "year",
            "color",
            "fuel_type",
            "transmission",
            "seating_capacity",
            "mileage",
            "daily_price",
            "status",
            "image",
            "features",
            "description",
            "is_featured",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
        self.fields["features"].widget.attrs["placeholder"] = "GPS, Bluetooth, Sunroof, Rear Camera"
        self.fields["description"].widget.attrs["placeholder"] = "Describe vehicle condition, comfort, and highlights..."


class CarBrandForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = CarBrand
        fields = ("name", "country", "description")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class ReviewForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Review
        fields = ("rating", "comment")
        widgets = {
            "rating": forms.Select(choices=[(i, f"{i} Star{'s' if i > 1 else ''}") for i in range(5, 0, -1)]),
            "comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Share your experience with this car..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()
