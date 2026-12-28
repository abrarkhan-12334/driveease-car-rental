from django.urls import path

from . import views

app_name = "cars"

urlpatterns = [
    path("", views.car_list_view, name="list"),
    path("<int:pk>/", views.car_detail_view, name="detail"),
    path("<int:pk>/review/", views.add_review_view, name="add_review"),
    # Admin management
    path("manage/", views.manage_cars_view, name="manage"),
    path("manage/add/", views.car_create_view, name="create"),
    path("manage/<int:pk>/edit/", views.car_update_view, name="update"),
    path("manage/<int:pk>/delete/", views.car_delete_view, name="delete"),
    path("manage/brands/", views.manage_brands_view, name="brands"),
]
