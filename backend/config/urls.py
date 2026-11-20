from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.restaurants.urls")),
    path("api/v1/", include("apps.menu.urls")),
    path("api/v1/", include("apps.tables.urls")),
    path("api/v1/", include("apps.dining.urls")),
    path("api/v1/", include("apps.ordering.urls")),
    path("api/v1/", include("apps.billing.urls")),
    path("api/v1/", include("apps.core.urls")),
    path("api/v1/", include("apps.commissions.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="api-docs"),
]
