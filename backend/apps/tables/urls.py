from django.urls import path

from .views import QRRegenerateView, QRView, TableDetailView, TableListCreateView, TableMarkCleanedView

urlpatterns = [
    path("restaurant/tables/", TableListCreateView.as_view(), name="tables"),
    path("restaurant/tables/<uuid:pk>/", TableDetailView.as_view(), name="table-detail"),
    path("restaurant/tables/<uuid:pk>/mark-cleaned/", TableMarkCleanedView.as_view(), name="table-mark-cleaned"),
    path("restaurant/qr/", QRView.as_view(), name="qr"),
    path("restaurant/qr/regenerate/", QRRegenerateView.as_view(), name="qr-regenerate"),
]
