import uuid
from decimal import Decimal

from django.db import models
from django.utils import timezone


def generate_transaction_id() -> str:
    return f"TXN-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"


class Payment(models.Model):
    """Simulated payment record for local development."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        PAID = "PAID", "Paid"
        FAILED = "FAILED", "Failed"
        REFUNDED = "REFUNDED", "Refunded"

    class Method(models.TextChoices):
        CARD = "CARD", "Credit / Debit Card"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank Transfer"
        MOBILE_WALLET = "MOBILE_WALLET", "Mobile Wallet"
        CASH = "CASH", "Cash on Pickup"

    booking = models.ForeignKey("bookings.Booking", on_delete=models.CASCADE, related_name="payments")
    transaction_id = models.CharField(max_length=40, unique=True, default=generate_transaction_id, editable=False)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    payment_method = models.CharField(max_length=20, choices=Method.choices, default=Method.CARD)
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING, db_index=True)
    card_last4 = models.CharField(max_length=4, blank=True, help_text="Simulated card last 4 digits")
    notes = models.CharField(max_length=255, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payments"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.transaction_id} - {self.amount} ({self.get_status_display()})"
