from django.urls import path

from . import views

app_name = "rentals"

urlpatterns = [
    path("manage/", views.manage_rentals_view, name="manage"),
    path("manage/<int:pk>/return/", views.return_vehicle_view, name="return_vehicle"),
]
