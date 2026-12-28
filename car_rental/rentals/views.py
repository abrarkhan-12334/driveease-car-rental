from decimal import Decimal

from django import forms
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import admin_required
from accounts.forms import BootstrapFormMixin
from bookings.models import Booking
from cars.models import Car
from .models import Rental


class ReturnVehicleForm(BootstrapFormMixin, forms.Form):
    actual_return_date = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    mileage_end = forms.IntegerField(min_value=0, label="Return Odometer (km)")
    damage_fee = forms.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.00"), initial=Decimal("0.00"))
    return_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Condition report, fuel level, scratches, etc."}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


@admin_required
def manage_rentals_view(request):
    """Admin view for tracking active, overdue, and returned rentals."""
    rentals = Rental.objects.select_related("booking", "booking__user", "car", "car__brand").all()

    # Automatically mark overdue rentals for accurate tracking
    today = timezone.localdate()
    Rental.objects.filter(status=Rental.Status.ACTIVE, expected_return_date__lt=today).update(
        status=Rental.Status.OVERDUE
    )

    status = request.GET.get("status", "").strip()
    if status in dict(Rental.Status.choices):
        rentals = rentals.filter(status=status)

    return render(
        request,
        "rentals/manage_rentals.html",
        {"rentals": rentals, "status_choices": Rental.Status.choices, "selected_status": status},
    )


@admin_required
def return_vehicle_view(request, pk):
    """Process vehicle return, calculate late return fee server-side, and free the car."""
    rental = get_object_or_404(
        Rental.objects.select_related("booking", "booking__user", "car", "car__brand"),
        pk=pk,
    )
    if rental.status == Rental.Status.RETURNED:
        messages.info(request, "This vehicle has already been returned.")
        return redirect("rentals:manage")

    if request.method == "POST":
        form = ReturnVehicleForm(request.POST)
        if form.is_valid():
            actual_date = form.cleaned_data["actual_return_date"]
            mileage_end = form.cleaned_data["mileage_end"]
            damage_fee = form.cleaned_data["damage_fee"]
            notes = form.cleaned_data["return_notes"]

            if mileage_end < rental.mileage_start:
                form.add_error("mileage_end", f"Return mileage cannot be less than start mileage ({rental.mileage_start} km).")
            else:
                late_days, late_fee = rental.calculate_late_fee(actual_date)
                with transaction.atomic():
                    rental.actual_return_date = actual_date
                    rental.mileage_end = mileage_end
                    rental.late_days = late_days
                    rental.late_fee = late_fee
                    rental.damage_fee = damage_fee
                    rental.return_notes = notes
                    rental.status = Rental.Status.RETURNED
                    rental.save()

                    booking = rental.booking
                    booking.status = Booking.Status.COMPLETED
                    booking.save(update_fields=["status", "updated_at"])

                    car = rental.car
                    car.status = Car.Status.AVAILABLE
                    car.mileage = mileage_end
                    car.save(update_fields=["status", "mileage", "updated_at"])

                messages.success(
                    request,
                    f"Vehicle returned for {booking.reference}. Late days: {late_days}, Late fee: {late_fee}.",
                )
                return redirect("rentals:manage")
    else:
        form = ReturnVehicleForm(
            initial={
                "actual_return_date": timezone.localdate(),
                "mileage_end": rental.mileage_start,
                "damage_fee": Decimal("0.00"),
            }
        )

    preview_late_days, preview_late_fee = rental.calculate_late_fee(timezone.localdate())
    return render(
        request,
        "rentals/return_vehicle.html",
        {
            "rental": rental,
            "form": form,
            "preview_late_days": preview_late_days,
            "preview_late_fee": preview_late_fee,
        },
    )
