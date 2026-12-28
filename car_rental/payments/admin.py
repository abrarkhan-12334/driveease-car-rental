from django.contrib import admin

from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("transaction_id", "booking", "amount", "payment_method", "status", "paid_at", "created_at")
    list_filter = ("status", "payment_method")
    search_fields = ("transaction_id", "booking__reference", "booking__user__username")
    readonly_fields = ("transaction_id", "created_at")
