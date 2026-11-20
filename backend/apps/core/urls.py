from django.urls import path

from .image_views import RestaurantImageUploadView, public_image

from .views import HealthView

urlpatterns = [
    path("restaurant/images/", RestaurantImageUploadView.as_view(), name="restaurant-image-upload"),
    path("public/images/<uuid:pk>/", public_image, name="public-image"),
    path("health/", HealthView.as_view(), name="health"),
]
