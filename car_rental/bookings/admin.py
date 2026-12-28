from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("reference", "user", "car", "pickup_date", "return_date", "rental_days", "total_amount", "status", "created_at")
    list_filter = ("status", "pickup_date")
    search_fields = ("reference", "user__username", "car__model_name", "car__registration_number")
    readonly_fields = ("reference", "rental_days", "daily_rate", "subtotal", "tax_amount", "total_amount", "created_at", "updated_at")
