from django.contrib import admin

from .models import Rental


@admin.register(Rental)
class RentalAdmin(admin.ModelAdmin):
    list_display = ("booking", "car", "expected_return_date", "actual_return_date", "late_days", "late_fee", "damage_fee", "status")
    list_filter = ("status",)
    search_fields = ("booking__reference", "car__model_name", "car__registration_number")
