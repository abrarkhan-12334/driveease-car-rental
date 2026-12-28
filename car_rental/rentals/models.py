from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.db import models
from django.utils import timezone


class Rental(models.Model):
    """Tracks actual vehicle checkout, return, duration, and late/damage fees."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        OVERDUE = "OVERDUE", "Overdue"
        RETURNED = "RETURNED", "Returned"

    booking = models.OneToOneField("bookings.Booking", on_delete=models.CASCADE, related_name="rental")
    car = models.ForeignKey("cars.Car", on_delete=models.PROTECT, related_name="rentals")
    checked_out_at = models.DateTimeField(default=timezone.now)
    expected_return_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)
    mileage_start = models.PositiveIntegerField(default=0)
    mileage_end = models.PositiveIntegerField(null=True, blank=True)
    late_days = models.PositiveIntegerField(default=0)
    late_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    damage_fee = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    return_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "rentals"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Rental for {self.booking.reference} ({self.get_status_display()})"

    @property
    def rental_duration_days(self) -> int:
        end_date = self.actual_return_date or timezone.localdate()
        return max(1, (end_date - self.booking.pickup_date).days)

    @property
    def is_overdue(self) -> bool:
        return self.status != self.Status.RETURNED and timezone.localdate() > self.expected_return_date

    def calculate_late_fee(self, return_date=None) -> tuple:
        """Return (late_days, late_fee) using server-side daily rate * multiplier."""
        actual = return_date or self.actual_return_date or timezone.localdate()
        late_days = max(0, (actual - self.expected_return_date).days)
        multiplier = Decimal(getattr(settings, "LATE_FEE_MULTIPLIER", Decimal("1.5")))
        late_fee = (Decimal(late_days) * self.booking.daily_rate * multiplier).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        return late_days, late_fee
