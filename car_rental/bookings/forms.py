from django import forms
from django.utils import timezone

from accounts.forms import BootstrapFormMixin
from .models import Booking


class BookingForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Booking
        fields = ("pickup_date", "return_date", "pickup_location", "return_location", "notes")
        widgets = {
            "pickup_date": forms.DateInput(attrs={"type": "date"}),
            "return_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2, "placeholder": "Optional notes or special requests..."}),
        }

    def __init__(self, *args, car=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.car = car
        self._apply_bootstrap()
        today_str = timezone.localdate().isoformat()
        self.fields["pickup_date"].widget.attrs["min"] = today_str
        self.fields["return_date"].widget.attrs["min"] = today_str

    def clean(self):
        cleaned = super().clean()
        pickup = cleaned.get("pickup_date")
        ret = cleaned.get("return_date")

        if pickup and pickup < timezone.localdate():
            self.add_error("pickup_date", "Pickup date cannot be in the past.")
        if pickup and ret and ret <= pickup:
            self.add_error("return_date", "Return date must be after the pickup date.")
        if pickup and ret and self.car:
            if not self.car.is_bookable:
                raise forms.ValidationError("This vehicle is currently unavailable for booking.")
            if Booking.has_date_conflict(self.car, pickup, ret):
                raise forms.ValidationError(
                    "Sorry, this car is already reserved for overlapping dates. Please choose another date range."
                )
        return cleaned
