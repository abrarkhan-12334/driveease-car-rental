from django.urls import path

from . import views

app_name = "bookings"

urlpatterns = [
    path("car/<int:car_id>/book/", views.create_booking_view, name="create"),
    path("api/car/<int:car_id>/calculate/", views.calculate_price_api, name="calculate_api"),
    path("my-bookings/", views.my_bookings_view, name="my_bookings"),
    path("<int:pk>/", views.booking_detail_view, name="detail"),
    path("<int:pk>/cancel/", views.cancel_booking_view, name="cancel"),
    # Admin management
    path("manage/", views.manage_bookings_view, name="manage"),
    path("manage/<int:pk>/<str:action>/", views.booking_action_view, name="action"),
]
