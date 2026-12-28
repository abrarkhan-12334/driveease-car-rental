import os
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg
from django.utils.text import slugify


def validate_image_file(file):
    """Allow only safe image extensions and enforce 5MB upload limit."""
    allowed_ext = {".jpg", ".jpeg", ".png", ".webp"}
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in allowed_ext:
        raise ValidationError(f"Unsupported file type '{ext}'. Allowed: JPG, JPEG, PNG, WEBP.")
    max_bytes = 5 * 1024 * 1024
    if file.size > max_bytes:
        raise ValidationError("Image file size cannot exceed 5 MB.")


def car_image_upload_path(instance, filename):
    ext = os.path.splitext(filename)[1].lower()
    return f"cars/{uuid.uuid4().hex}{ext}"


class CarBrand(models.Model):
    """Vehicle brand / manufacturer."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    country = models.CharField(max_length=80, blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "car_brands"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Car(models.Model):
    """Rental fleet vehicle."""

    class FuelType(models.TextChoices):
        PETROL = "PETROL", "Petrol"
        DIESEL = "DIESEL", "Diesel"
        HYBRID = "HYBRID", "Hybrid"
        ELECTRIC = "ELECTRIC", "Electric"

    class Transmission(models.TextChoices):
        AUTOMATIC = "AUTOMATIC", "Automatic"
        MANUAL = "MANUAL", "Manual"

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        RENTED = "RENTED", "Rented"
        MAINTENANCE = "MAINTENANCE", "Maintenance"
        UNAVAILABLE = "UNAVAILABLE", "Unavailable"

    brand = models.ForeignKey(CarBrand, on_delete=models.PROTECT, related_name="cars")
    model_name = models.CharField(max_length=100, verbose_name="Model")
    slug = models.SlugField(max_length=150, unique=True, blank=True)
    registration_number = models.CharField(max_length=30, unique=True)
    year = models.PositiveIntegerField(
        validators=[MinValueValidator(1990), MaxValueValidator(2030)]
    )
    color = models.CharField(max_length=40, blank=True, default="Silver")
    fuel_type = models.CharField(max_length=15, choices=FuelType.choices, default=FuelType.PETROL, db_index=True)
    transmission = models.CharField(max_length=15, choices=Transmission.choices, default=Transmission.AUTOMATIC, db_index=True)
    seating_capacity = models.PositiveSmallIntegerField(
        default=5, validators=[MinValueValidator(2), MaxValueValidator(16)]
    )
    mileage = models.PositiveIntegerField(default=0, help_text="Odometer reading in km")
    daily_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("1.00"))],
    )
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.AVAILABLE, db_index=True)
    image = models.ImageField(
        upload_to=car_image_upload_path,
        blank=True,
        null=True,
        validators=[validate_image_file],
    )
    description = models.TextField(blank=True)
    features = models.CharField(
        max_length=255,
        blank=True,
        help_text="Comma-separated features (e.g. GPS, Bluetooth, Sunroof, Rear Camera)",
    )
    is_featured = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "cars"
        ordering = ["-is_featured", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(f"{self.brand.name}-{self.model_name}-{self.year}-{self.registration_number}")
            self.slug = base[:150]
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.brand.name} {self.model_name} ({self.year})"

    @property
    def full_name(self) -> str:
        return f"{self.brand.name} {self.model_name}"

    @property
    def feature_list(self):
        if not self.features:
            return []
        return [f.strip() for f in self.features.split(",") if f.strip()]

    @property
    def average_rating(self) -> float:
        avg = self.reviews.aggregate(avg=Avg("rating"))["avg"]
        return round(float(avg), 1) if avg else 0.0

    @property
    def review_count(self) -> int:
        return self.reviews.count()

    @property
    def is_bookable(self) -> bool:
        return self.status not in (self.Status.MAINTENANCE, self.Status.UNAVAILABLE)


class Review(models.Model):
    """Customer rating & review for a car."""

    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "reviews"
        ordering = ["-created_at"]
        unique_together = ("car", "user")

    def __str__(self):
        return f"{self.car} - {self.rating}/5 by {self.user.username}"
