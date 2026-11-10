from django.urls import path

from .views import QRRegenerateView, QRView, TableDetailView, TableListCreateView

urlpatterns = [
    path("restaurant/tables/", TableListCreateView.as_view(), name="tables"),
    path("restaurant/tables/<uuid:pk>/", TableDetailView.as_view(), name="table-detail"),
    path("restaurant/qr/", QRView.as_view(), name="qr"),
    path("restaurant/qr/regenerate/", QRRegenerateView.as_view(), name="qr-regenerate"),
]
