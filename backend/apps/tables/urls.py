from django.urls import path

from .views import PublicTableEntryView, QRRegenerateView, QRView, TableDetailView, TableListCreateView, TableMarkCleanedView, TableQRView

urlpatterns = [
    path("restaurant/tables/", TableListCreateView.as_view(), name="tables"),
    path("restaurant/tables/<uuid:pk>/", TableDetailView.as_view(), name="table-detail"),
    path("restaurant/tables/<uuid:pk>/mark-cleaned/", TableMarkCleanedView.as_view(), name="table-mark-cleaned"),
    path("restaurant/tables/<uuid:pk>/qr/", TableQRView.as_view(), name="table-qr"),
    path("public/t/<str:token>/", PublicTableEntryView.as_view(), name="public-table-entry"),
    path("restaurant/qr/", QRView.as_view(), name="qr"),
    path("restaurant/qr/regenerate/", QRRegenerateView.as_view(), name="qr-regenerate"),
]
