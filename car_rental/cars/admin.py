from django.contrib import admin

from .models import Car, CarBrand, Review


@admin.register(CarBrand)
class CarBrandAdmin(admin.ModelAdmin):
    list_display = ("name", "country", "slug", "created_at")
    search_fields = ("name", "country")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = ("full_name", "registration_number", "year", "fuel_type", "transmission", "daily_price", "status", "is_featured")
    list_filter = ("brand", "fuel_type", "transmission", "status", "is_featured")
    search_fields = ("model_name", "registration_number", "brand__name")
    list_editable = ("status", "is_featured", "daily_price")


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("car", "user", "rating", "created_at")
    list_filter = ("rating",)
    search_fields = ("car__model_name", "user__username", "comment")
