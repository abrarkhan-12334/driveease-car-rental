import uuid
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def generate_booking_reference() -> str:
    return f"CRB-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


class Booking(models.Model):
    """Customer car reservation with server-side pricing & overlap protection."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"
        REJECTED = "REJECTED", "Rejected"

    ACTIVE_BLOCKING_STATUSES = (Status.PENDING, Status.APPROVED, Status.ACTIVE)

    reference = models.CharField(max_length=30, unique=True, default=generate_booking_reference, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookings")
    car = models.ForeignKey("cars.Car", on_delete=models.PROTECT, related_name="bookings")
    pickup_date = models.DateField(db_index=True)
    return_date = models.DateField(db_index=True)
    pickup_location = models.CharField(max_length=150, default="Main City Branch")
    return_location = models.CharField(max_length=150, default="Main City Branch")

    # Server-calculated pricing snapshot (never trusted from client input)
    rental_days = models.PositiveIntegerField(default=1)
    daily_rate = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))

    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING, db_index=True)
    notes = models.TextField(blank=True)
    cancellation_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reference} - {self.car.full_name} ({self.user.username})"

    @staticmethod
    def has_date_conflict(car, pickup_date, return_date, exclude_pk=None) -> bool:
        """Check whether another active/pending/approved booking overlaps the date range."""
        qs = Booking.objects.filter(
            car=car,
            status__in=Booking.ACTIVE_BLOCKING_STATUSES,
            pickup_date__lte=return_date,
            return_date__gte=pickup_date,
        )
        if exclude_pk:
            qs = qs.exclude(pk=exclude_pk)
        return qs.exists()

    @staticmethod
    def calculate_price_breakdown(daily_price: Decimal, pickup_date, return_date) -> dict:
        """Single source of truth for rental price calculations (inclusive/standard day count)."""
        days = (return_date - pickup_date).days
        if days < 1:
            days = 1
        subtotal = (Decimal(daily_price) * Decimal(days)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        tax_rate = Decimal(getattr(settings, "TAX_RATE", Decimal("0.05")))
        tax_amount = (subtotal * tax_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total_amount = (subtotal + tax_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return {
            "rental_days": days,
            "daily_rate": Decimal(daily_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "subtotal": subtotal,
            "tax_amount": tax_amount,
            "total_amount": total_amount,
            "tax_percent": int(tax_rate * 100),
        }

    def clean(self):
        super().clean()
        if self.pickup_date and self.return_date:
            if self.return_date <= self.pickup_date:
                raise ValidationError({"return_date": "Return date must be after pickup date."})
            if not self.pk and self.pickup_date < timezone.localdate():
                raise ValidationError({"pickup_date": "Pickup date cannot be in the past."})
            if self.car_id and self.status in self.ACTIVE_BLOCKING_STATUSES:
                if self.has_date_conflict(self.car, self.pickup_date, self.return_date, exclude_pk=self.pk):
                    raise ValidationError(
                        "This vehicle is already booked for overlapping dates. Please choose different dates."
                    )

    def recalculate_totals(self):
        breakdown = self.calculate_price_breakdown(self.car.daily_price, self.pickup_date, self.return_date)
        self.rental_days = breakdown["rental_days"]
        self.daily_rate = breakdown["daily_rate"]
        self.subtotal = breakdown["subtotal"]
        self.tax_amount = breakdown["tax_amount"]
        self.total_amount = breakdown["total_amount"]

    @property
    def can_cancel(self) -> bool:
        """Cancellation policy: allowed for Pending or Approved bookings before pickup date."""
        if self.status == self.Status.PENDING:
            return True
        if self.status == self.Status.APPROVED and self.pickup_date > timezone.localdate():
            return True
        return False

    @property
    def is_paid(self) -> bool:
        return self.payments.filter(status="PAID").exists()

    @property
    def grand_total(self) -> Decimal:
        """Booking total plus any late/damage fees recorded on the Rental."""
        extra = Decimal("0.00")
        if hasattr(self, "rental"):
            extra = self.rental.late_fee + self.rental.damage_fee
        return self.total_amount + extra
