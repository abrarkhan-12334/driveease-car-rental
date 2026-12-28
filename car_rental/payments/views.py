from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.decorators import admin_required
from accounts.forms import BootstrapFormMixin
from bookings.models import Booking
from .models import Payment


class SimulatedPaymentForm(BootstrapFormMixin, forms.Form):
    payment_method = forms.ChoiceField(choices=Payment.Method.choices, initial=Payment.Method.CARD)
    card_number = forms.CharField(
        max_length=19,
        required=False,
        label="Card Number (Simulated)",
        widget=forms.TextInput(attrs={"placeholder": "4242 4242 4242 4242"}),
    )
    simulate_outcome = forms.ChoiceField(
        choices=[("PAID", "Simulate Successful Payment"), ("PENDING", "Pay Later / Cash Pending"), ("FAILED", "Simulate Failed Payment")],
        initial="PAID",
        label="Simulation Mode",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


@login_required
def checkout_view(request, booking_id):
    """Simulated payment checkout using server-computed booking total."""
    booking = get_object_or_404(Booking.objects.select_related("car", "car__brand", "user"), pk=booking_id)
    if booking.user != request.user and not request.user.is_admin_user:
        return HttpResponseForbidden("You are not authorized to pay for this booking.")

    if booking.status in (Booking.Status.CANCELLED, Booking.Status.REJECTED):
        messages.error(request, "Cannot process payment for a cancelled or rejected booking.")
        return redirect("bookings:detail", pk=booking.pk)

    if booking.is_paid:
        latest_paid = booking.payments.filter(status=Payment.Status.PAID).first()
        messages.info(request, "This booking has already been paid.")
        return redirect("payments:receipt", pk=latest_paid.pk)

    if request.method == "POST":
        form = SimulatedPaymentForm(request.POST)
        if form.is_valid():
            method = form.cleaned_data["payment_method"]
            outcome = form.cleaned_data["simulate_outcome"]
            raw_card = "".join(ch for ch in form.cleaned_data.get("card_number", "") if ch.isdigit())
            last4 = raw_card[-4:] if len(raw_card) >= 4 else ""

            with transaction.atomic():
                # Always compute amount server-side from booking record
                amount_due = booking.grand_total
                payment = Payment.objects.create(
                    booking=booking,
                    amount=amount_due,
                    payment_method=method,
                    status=outcome,
                    card_last4=last4,
                    paid_at=timezone.now() if outcome == Payment.Status.PAID else None,
                    notes="Simulated local development payment",
                )
            if outcome == Payment.Status.PAID:
                messages.success(request, f"Payment successful! Receipt {payment.transaction_id} is ready.")
                return redirect("payments:receipt", pk=payment.pk)
            elif outcome == Payment.Status.PENDING:
                messages.info(request, f"Payment recorded as Pending ({payment.transaction_id}).")
                return redirect("bookings:detail", pk=booking.pk)
            else:
                messages.error(request, "Simulated payment failed. You can try again below.")
    else:
        form = SimulatedPaymentForm()

    return render(request, "payments/checkout.html", {"booking": booking, "form": form})


@login_required
def payment_history_view(request):
    payments = Payment.objects.select_related("booking", "booking__car", "booking__car__brand").filter(
        booking__user=request.user
    )
    return render(request, "payments/payment_history.html", {"payments": payments})


@login_required
def receipt_view(request, pk):
    payment = get_object_or_404(
        Payment.objects.select_related("booking", "booking__car", "booking__car__brand", "booking__user"),
        pk=pk,
    )
    if payment.booking.user != request.user and not request.user.is_admin_user:
        return HttpResponseForbidden("You are not authorized to view this receipt.")
    return render(request, "payments/receipt.html", {"payment": payment, "booking": payment.booking})


@admin_required
def manage_payments_view(request):
    payments = Payment.objects.select_related("booking", "booking__user", "booking__car").all()
    status = request.GET.get("status", "").strip()
    if status in dict(Payment.Status.choices):
        payments = payments.filter(status=status)
    return render(
        request,
        "payments/manage_payments.html",
        {"payments": payments, "status_choices": Payment.Status.choices, "selected_status": status},
    )
