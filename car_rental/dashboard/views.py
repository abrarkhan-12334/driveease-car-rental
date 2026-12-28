import json
from datetime import timedelta

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import redirect, render
from django.utils import timezone

from accounts.decorators import admin_required
from accounts.forms import BootstrapFormMixin
from accounts.models import User
from bookings.models import Booking
from cars.models import Car, CarBrand
from payments.models import Payment
from rentals.models import Rental
from .models import ContactMessage


class ContactForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("name", "email", "subject", "message")
        widgets = {"message": forms.Textarea(attrs={"rows": 5, "placeholder": "How can we help you?"})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


def home_view(request):
    featured_cars = Car.objects.select_related("brand").filter(is_featured=True)[:6]
    if not featured_cars.exists():
        featured_cars = Car.objects.select_related("brand").all()[:6]
    context = {
        "featured_cars": featured_cars,
        "brands": CarBrand.objects.all(),
        "total_cars": Car.objects.count(),
        "total_customers": User.objects.filter(role=User.Role.CUSTOMER).count(),
        "total_bookings": Booking.objects.count(),
    }
    return render(request, "home.html", context)


def about_view(request):
    return render(
        request,
        "about.html",
        {
            "total_cars": Car.objects.count(),
            "total_brands": CarBrand.objects.count(),
            "total_customers": User.objects.filter(role=User.Role.CUSTOMER).count(),
        },
    )


def contact_view(request):
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Thank you for contacting us! We'll reply shortly.")
            return redirect("contact")
    else:
        initial = {}
        if request.user.is_authenticated:
            initial = {"name": request.user.get_full_name() or request.user.username, "email": request.user.email}
        form = ContactForm(initial=initial)
    return render(request, "contact.html", {"form": form})


@login_required
def dashboard_redirect_view(request):
    if request.user.is_admin_user:
        return redirect("dashboard:admin")
    return redirect("dashboard:customer")


@login_required
def customer_dashboard_view(request):
    user_bookings = Booking.objects.select_related("car", "car__brand").filter(user=request.user)
    user_payments = Payment.objects.select_related("booking", "booking__car").filter(booking__user=request.user)

    stats = {
        "total_bookings": user_bookings.count(),
        "pending_bookings": user_bookings.filter(status=Booking.Status.PENDING).count(),
        "active_bookings": user_bookings.filter(status__in=[Booking.Status.APPROVED, Booking.Status.ACTIVE]).count(),
        "completed_bookings": user_bookings.filter(status=Booking.Status.COMPLETED).count(),
        "total_spent": user_payments.filter(status=Payment.Status.PAID).aggregate(total=Sum("amount"))["total"] or 0,
    }
    return render(
        request,
        "dashboard/customer_dashboard.html",
        {
            "stats": stats,
            "recent_bookings": user_bookings[:6],
            "recent_payments": user_payments[:5],
            "available_cars": Car.objects.select_related("brand").filter(status=Car.Status.AVAILABLE)[:3],
        },
    )


@admin_required
def admin_dashboard_view(request):
    # Refresh overdue statuses
    Rental.objects.filter(status=Rental.Status.ACTIVE, expected_return_date__lt=timezone.localdate()).update(
        status=Rental.Status.OVERDUE
    )

    stats = {
        "total_customers": User.objects.filter(role=User.Role.CUSTOMER).count(),
        "total_cars": Car.objects.count(),
        "available_cars": Car.objects.filter(status=Car.Status.AVAILABLE).count(),
        "rented_cars": Car.objects.filter(status=Car.Status.RENTED).count(),
        "total_bookings": Booking.objects.count(),
        "pending_bookings": Booking.objects.filter(status=Booking.Status.PENDING).count(),
        "completed_bookings": Booking.objects.filter(status=Booking.Status.COMPLETED).count(),
        "total_revenue": Payment.objects.filter(status=Payment.Status.PAID).aggregate(total=Sum("amount"))["total"] or 0,
        "overdue_rentals": Rental.objects.filter(status=Rental.Status.OVERDUE).count(),
        "unread_messages": ContactMessage.objects.filter(is_read=False).count(),
    }

    # Bookings by status chart data
    status_counts = (
        Booking.objects.values("status").annotate(count=Count("id")).order_by("status")
    )
    status_labels = [dict(Booking.Status.choices).get(item["status"], item["status"]) for item in status_counts]
    status_values = [item["count"] for item in status_counts]

    # Monthly revenue (last 6 months)
    six_months_ago = timezone.now() - timedelta(days=180)
    monthly_qs = (
        Payment.objects.filter(status=Payment.Status.PAID, paid_at__gte=six_months_ago)
        .annotate(month=TruncMonth("paid_at"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )
    revenue_labels = [row["month"].strftime("%b %Y") for row in monthly_qs if row["month"]]
    revenue_values = [float(row["total"]) for row in monthly_qs if row["month"]]

    recent_bookings = Booking.objects.select_related("car", "car__brand", "user").all()[:8]
    recent_messages = ContactMessage.objects.all()[:5]

    return render(
        request,
        "dashboard/admin_dashboard.html",
        {
            "stats": stats,
            "recent_bookings": recent_bookings,
            "recent_messages": recent_messages,
            "status_labels_json": json.dumps(status_labels),
            "status_values_json": json.dumps(status_values),
            "revenue_labels_json": json.dumps(revenue_labels),
            "revenue_values_json": json.dumps(revenue_values),
        },
    )
