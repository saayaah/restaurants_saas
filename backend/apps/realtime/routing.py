from django.urls import path

from .consumers import KitchenConsumer, SessionConsumer

websocket_urlpatterns = [
    path("ws/kitchen/", KitchenConsumer.as_asgi()),
    path("ws/session/<str:token>/", SessionConsumer.as_asgi()),
]
