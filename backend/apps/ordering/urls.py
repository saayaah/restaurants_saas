from django.urls import path

from .views import CartValidateView

urlpatterns = [
    path("public/r/<str:token>/cart/validate/", CartValidateView.as_view(), name="cart-validate"),
]
