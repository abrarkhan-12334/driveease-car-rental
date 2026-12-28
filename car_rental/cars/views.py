from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import admin_required
from bookings.models import Booking
from .forms import CarBrandForm, CarForm, ReviewForm
from .models import Car, CarBrand, Review


def car_list_view(request):
    """Public car catalog with search, filtering, sorting, and pagination."""
    cars = Car.objects.select_related("brand").annotate(avg_rating=Avg("reviews__rating"))

    q = request.GET.get("q", "").strip()
    brand_id = request.GET.get("brand", "").strip()
    fuel = request.GET.get("fuel", "").strip()
    transmission = request.GET.get("transmission", "").strip()
    min_price = request.GET.get("min_price", "").strip()
    max_price = request.GET.get("max_price", "").strip()
    status = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "featured").strip()

    if q:
        cars = cars.filter(
            Q(model_name__icontains=q)
            | Q(brand__name__icontains=q)
            | Q(description__icontains=q)
            | Q(registration_number__icontains=q)
        )
    if brand_id.isdigit():
        cars = cars.filter(brand_id=int(brand_id))
    if fuel in dict(Car.FuelType.choices):
        cars = cars.filter(fuel_type=fuel)
    if transmission in dict(Car.Transmission.choices):
        cars = cars.filter(transmission=transmission)
    if status in dict(Car.Status.choices):
        cars = cars.filter(status=status)
    try:
        if min_price:
            cars = cars.filter(daily_price__gte=float(min_price))
    except ValueError:
        pass
    try:
        if max_price:
            cars = cars.filter(daily_price__lte=float(max_price))
    except ValueError:
        pass

    sort_map = {
        "price_asc": "daily_price",
        "price_desc": "-daily_price",
        "newest": "-year",
        "featured": "-is_featured",
    }
    cars = cars.order_by(sort_map.get(sort, "-is_featured"), "-created_at")

    paginator = Paginator(cars, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "brands": CarBrand.objects.all(),
        "fuel_choices": Car.FuelType.choices,
        "transmission_choices": Car.Transmission.choices,
        "status_choices": Car.Status.choices,
        "filters": {
            "q": q,
            "brand": brand_id,
            "fuel": fuel,
            "transmission": transmission,
            "min_price": min_price,
            "max_price": max_price,
            "status": status,
            "sort": sort,
        },
        "total_results": paginator.count,
    }
    return render(request, "cars/car_list.html", context)


def car_detail_view(request, pk):
    """Car detail page with availability schedule, specs, and customer reviews."""
    car = get_object_or_404(Car.objects.select_related("brand"), pk=pk)
    reviews = car.reviews.select_related("user")
    upcoming_bookings = (
        Booking.objects.filter(car=car, status__in=Booking.ACTIVE_BLOCKING_STATUSES)
        .order_by("pickup_date")
        .values("pickup_date", "return_date", "status")[:10]
    )
    related_cars = (
        Car.objects.select_related("brand")
        .filter(Q(brand=car.brand) | Q(transmission=car.transmission))
        .exclude(pk=car.pk)[:3]
    )

    user_review = None
    review_form = None
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        review_form = ReviewForm(instance=user_review)

    context = {
        "car": car,
        "reviews": reviews,
        "user_review": user_review,
        "review_form": review_form,
        "upcoming_bookings": upcoming_bookings,
        "related_cars": related_cars,
    }
    return render(request, "cars/car_detail.html", context)


@login_required
def add_review_view(request, pk):
    """Create or update a customer review for a car."""
    car = get_object_or_404(Car, pk=pk)
    if request.method == "POST":
        existing = Review.objects.filter(car=car, user=request.user).first()
        form = ReviewForm(request.POST, instance=existing)
        if form.is_valid():
            review = form.save(commit=False)
            review.car = car
            review.user = request.user
            review.save()
            messages.success(request, "Thank you! Your review has been saved.")
        else:
            messages.error(request, "Please provide a valid rating and comment.")
    return redirect("cars:detail", pk=car.pk)


@admin_required
def manage_cars_view(request):
    """Admin fleet management list."""
    q = request.GET.get("q", "").strip()
    cars = Car.objects.select_related("brand").all()
    if q:
        cars = cars.filter(
            Q(model_name__icontains=q)
            | Q(brand__name__icontains=q)
            | Q(registration_number__icontains=q)
        )
    paginator = Paginator(cars.order_by("-created_at"), 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "cars/manage_cars.html", {"page_obj": page_obj, "q": q})


@admin_required
def car_create_view(request):
    if request.method == "POST":
        form = CarForm(request.POST, request.FILES)
        if form.is_valid():
            car = form.save()
            messages.success(request, f"Car '{car.full_name}' added to the fleet.")
            return redirect("cars:manage")
        messages.error(request, "Please correct the errors below.")
    else:
        form = CarForm()
    return render(request, "cars/car_form.html", {"form": form, "title": "Add New Car", "is_edit": False})


@admin_required
def car_update_view(request, pk):
    car = get_object_or_404(Car, pk=pk)
    if request.method == "POST":
        form = CarForm(request.POST, request.FILES, instance=car)
        if form.is_valid():
            car = form.save()
            messages.success(request, f"Car '{car.full_name}' updated successfully.")
            return redirect("cars:manage")
        messages.error(request, "Please correct the errors below.")
    else:
        form = CarForm(instance=car)
    return render(
        request,
        "cars/car_form.html",
        {"form": form, "car": car, "title": f"Edit {car.full_name}", "is_edit": True},
    )


@admin_required
def car_delete_view(request, pk):
    car = get_object_or_404(Car, pk=pk)
    if request.method == "POST":
        name = car.full_name
        try:
            car.delete()
            messages.success(request, f"Car '{name}' was deleted.")
        except ProtectedError:
            messages.error(
                request,
                f"Cannot delete '{name}' because it has existing booking or rental records. "
                "Set its status to Unavailable instead.",
            )
    return redirect("cars:manage")


@admin_required
def manage_brands_view(request):
    brands = CarBrand.objects.all()
    if request.method == "POST":
        form = CarBrandForm(request.POST)
        if form.is_valid():
            brand = form.save()
            messages.success(request, f"Brand '{brand.name}' created.")
            return redirect("cars:brands")
    else:
        form = CarBrandForm()
    return render(request, "cars/manage_brands.html", {"brands": brands, "form": form})
