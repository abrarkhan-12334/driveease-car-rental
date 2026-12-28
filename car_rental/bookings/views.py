from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from accounts.decorators import admin_required
from cars.models import Car
from rentals.models import Rental
from .forms import BookingForm
from .models import Booking


@login_required
def create_booking_view(request, car_id):
    """Create a booking with atomic transaction, overlap prevention, and server-side pricing."""
    car = get_object_or_404(Car.objects.select_related("brand"), pk=car_id)

    if not car.is_bookable:
        messages.error(request, f"{car.full_name} is currently unavailable for booking.")
        return redirect("cars:detail", pk=car.pk)

    if request.method == "POST":
        form = BookingForm(request.POST, car=car)
        if form.is_valid():
            try:
                with transaction.atomic():
                    # Lock car row to prevent race-condition double bookings
                    locked_car = Car.objects.select_for_update().get(pk=car.pk)
                    booking = form.save(commit=False)
                    booking.user = request.user
                    booking.car = locked_car
                    booking.status = Booking.Status.PENDING
                    booking.recalculate_totals()
                    booking.full_clean()
                    booking.save()
                messages.success(
                    request,
                    f"Booking {booking.reference} created! Complete the simulated payment below to confirm.",
                )
                return redirect("payments:checkout", booking_id=booking.pk)
            except ValidationError as exc:
                for msg in exc.messages:
                    messages.error(request, msg)
        else:
            messages.error(request, "Please fix the errors in your booking form.")
    else:
        initial = {}
        pickup_param = parse_date(request.GET.get("pickup", ""))
        return_param = parse_date(request.GET.get("return", ""))
        if pickup_param:
            initial["pickup_date"] = pickup_param
        if return_param:
            initial["return_date"] = return_param
        form = BookingForm(initial=initial, car=car)

    upcoming_bookings = Booking.objects.filter(
        car=car, status__in=Booking.ACTIVE_BLOCKING_STATUSES
    ).order_by("pickup_date")

    return render(
        request,
        "bookings/booking_form.html",
        {"form": form, "car": car, "upcoming_bookings": upcoming_bookings},
    )


def calculate_price_api(request, car_id):
    """JSON endpoint for live rental cost preview (server-side calculation)."""
    car = get_object_or_404(Car, pk=car_id)
    pickup = parse_date(request.GET.get("pickup", ""))
    ret = parse_date(request.GET.get("return", ""))
    if not pickup or not ret or ret <= pickup:
        return JsonResponse({"valid": False, "error": "Return date must be after pickup date."}, status=400)

    conflict = Booking.has_date_conflict(car, pickup, ret)
    breakdown = Booking.calculate_price_breakdown(car.daily_price, pickup, ret)
    return JsonResponse(
        {
            "valid": True,
            "conflict": conflict,
            "rental_days": breakdown["rental_days"],
            "daily_rate": str(breakdown["daily_rate"]),
            "subtotal": str(breakdown["subtotal"]),
            "tax_amount": str(breakdown["tax_amount"]),
            "tax_percent": breakdown["tax_percent"],
            "total_amount": str(breakdown["total_amount"]),
        }
    )


@login_required
def my_bookings_view(request):
    """Customer booking history with optional status filter."""
    bookings = Booking.objects.select_related("car", "car__brand").filter(user=request.user)
    status = request.GET.get("status", "").strip()
    if status in dict(Booking.Status.choices):
        bookings = bookings.filter(status=status)
    return render(
        request,
        "bookings/my_bookings.html",
        {"bookings": bookings, "status_choices": Booking.Status.choices, "selected_status": status},
    )


@login_required
def booking_detail_view(request, pk):
    booking = get_object_or_404(
        Booking.objects.select_related("car", "car__brand", "user"),
        pk=pk,
    )
    if booking.user != request.user and not request.user.is_admin_user:
        return HttpResponseForbidden("You are not authorized to view this booking.")

    payments = booking.payments.all()
    rental = getattr(booking, "rental", None)
    return render(
        request,
        "bookings/booking_detail.html",
        {"booking": booking, "payments": payments, "rental": rental},
    )


@login_required
def cancel_booking_view(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if booking.user != request.user and not request.user.is_admin_user:
        return HttpResponseForbidden("You are not authorized to cancel this booking.")

    if request.method == "POST":
        if not booking.can_cancel and not request.user.is_admin_user:
            messages.error(request, "This booking cannot be cancelled under our booking policy.")
            return redirect("bookings:detail", pk=booking.pk)

        reason = request.POST.get("reason", "").strip()[:255] or "Cancelled by user"
        with transaction.atomic():
            booking.status = Booking.Status.CANCELLED
            booking.cancellation_reason = reason
            booking.save(update_fields=["status", "cancellation_reason", "updated_at"])
            # Release car if it was marked rented solely for this booking
            if booking.car.status == Car.Status.RENTED:
                booking.car.status = Car.Status.AVAILABLE
                booking.car.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Booking {booking.reference} has been cancelled.")
    return redirect("bookings:detail", pk=booking.pk)


@admin_required
def manage_bookings_view(request):
    bookings = Booking.objects.select_related("car", "car__brand", "user").all()
    status = request.GET.get("status", "").strip()
    q = request.GET.get("q", "").strip()
    if status in dict(Booking.Status.choices):
        bookings = bookings.filter(status=status)
    if q:
        bookings = bookings.filter(reference__icontains=q) | bookings.filter(user__username__icontains=q)
    return render(
        request,
        "bookings/manage_bookings.html",
        {
            "bookings": bookings,
            "status_choices": Booking.Status.choices,
            "selected_status": status,
            "q": q,
        },
    )


@admin_required
def booking_action_view(request, pk, action):
    """Admin actions: approve, reject, or hand over (start rental)."""
    booking = get_object_or_404(Booking.objects.select_related("car"), pk=pk)
    if request.method != "POST":
        return redirect("bookings:manage")

    with transaction.atomic():
        if action == "approve" and booking.status == Booking.Status.PENDING:
            if Booking.has_date_conflict(booking.car, booking.pickup_date, booking.return_date, exclude_pk=booking.pk):
                messages.error(request, "Cannot approve: date conflict with another active booking.")
            else:
                booking.status = Booking.Status.APPROVED
                booking.save(update_fields=["status", "updated_at"])
                messages.success(request, f"Booking {booking.reference} approved.")
        elif action == "reject" and booking.status == Booking.Status.PENDING:
            booking.status = Booking.Status.REJECTED
            booking.cancellation_reason = request.POST.get("reason", "Rejected by admin")[:255]
            booking.save(update_fields=["status", "cancellation_reason", "updated_at"])
            messages.info(request, f"Booking {booking.reference} rejected.")
        elif action == "checkout" and booking.status == Booking.Status.APPROVED:
            booking.status = Booking.Status.ACTIVE
            booking.save(update_fields=["status", "updated_at"])
            booking.car.status = Car.Status.RENTED
            booking.car.save(update_fields=["status", "updated_at"])
            Rental.objects.get_or_create(
                booking=booking,
                defaults={
                    "car": booking.car,
                    "checked_out_at": timezone.now(),
                    "expected_return_date": booking.return_date,
                    "mileage_start": booking.car.mileage,
                    "status": Rental.Status.ACTIVE,
                },
            )
            messages.success(request, f"Vehicle checked out for booking {booking.reference}.")
        else:
            messages.warning(request, "Action is not valid for the current booking status.")

    next_url = request.POST.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect("bookings:manage")
