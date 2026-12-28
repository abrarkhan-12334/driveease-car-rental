from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("checkout/<int:booking_id>/", views.checkout_view, name="checkout"),
    path("history/", views.payment_history_view, name="history"),
    path("receipt/<int:pk>/", views.receipt_view, name="receipt"),
    path("manage/", views.manage_payments_view, name="manage"),
]
