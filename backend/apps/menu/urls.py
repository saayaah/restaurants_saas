from django.urls import path

from .views import (
    CategoryDetailView,
    CategoryListCreateView,
    ItemDetailView,
    ItemListCreateView,
    ModifierGroupCreateView,
    ModifierGroupDetailView,
    ModifierOptionCreateView,
    ModifierOptionDetailView,
    PublicMenuView,
)

urlpatterns = [
    path("restaurant/categories/", CategoryListCreateView.as_view(), name="categories"),
    path("restaurant/categories/<uuid:pk>/", CategoryDetailView.as_view(), name="category-detail"),
    path("restaurant/items/", ItemListCreateView.as_view(), name="items"),
    path("restaurant/items/<uuid:pk>/", ItemDetailView.as_view(), name="item-detail"),
    path("restaurant/items/<uuid:pk>/modifier-groups/", ModifierGroupCreateView.as_view(), name="modifier-group-create"),
    path("restaurant/modifier-groups/<uuid:pk>/", ModifierGroupDetailView.as_view(), name="modifier-group-detail"),
    path("restaurant/modifier-groups/<uuid:pk>/options/", ModifierOptionCreateView.as_view(), name="modifier-option-create"),
    path("restaurant/modifier-options/<uuid:pk>/", ModifierOptionDetailView.as_view(), name="modifier-option-detail"),
    path("public/r/<str:token>/menu/", PublicMenuView.as_view(), name="public-menu"),
]
