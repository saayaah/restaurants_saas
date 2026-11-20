from .history_views import OrderHistoryView
from django.urls import path

from .kitchen_views import KitchenOrdersView, OrderStatusView
from .views import CartValidateView

urlpatterns = [
    path("restaurant/orders/history/", OrderHistoryView.as_view(), name="order-history"),
    path("public/r/<str:token>/cart/validate/", CartValidateView.as_view(), name="cart-validate"),
    path("kitchen/orders/", KitchenOrdersView.as_view(), name="kitchen-orders"),
    path("kitchen/orders/<uuid:pk>/status/", OrderStatusView.as_view(), name="kitchen-order-status"),
    path("restaurant/orders/<uuid:pk>/status/", OrderStatusView.as_view(), name="owner-order-status"),
]
