from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.core.views import ServiceAwareAPIView
from apps.restaurants.base import OwnerAPIView, get_for_restaurant
from apps.restaurants.services import is_accepting_orders
from apps.tables.services import resolve_token

from .models import Category, MenuItem, ModifierGroup, ModifierOption
from .serializers import (
    CategoryWriteSerializer,
    MenuItemUpdateSerializer,
    MenuItemWriteSerializer,
    ModifierGroupUpdateSerializer,
    ModifierGroupWriteSerializer,
    ModifierOptionUpdateSerializer,
    ModifierOptionWriteSerializer,
    paise_to_rupees,
    rupees_to_paise,
)


# ---------- output helpers ----------


def _category(c):
    return {"id": str(c.id), "name": c.name, "sort_order": c.sort_order, "is_active": c.is_active}


def _option(o):
    return {
        "id": str(o.id),
        "name": o.name,
        "extra_price": paise_to_rupees(o.extra_price_paise),
        "is_available": o.is_available,
        "is_active": o.is_active,
    }


def _group(g):
    return {
        "id": str(g.id),
        "name": g.name,
        "min_select": g.min_select,
        "max_select": g.max_select,
        "is_required": g.is_required,
        "is_active": g.is_active,
        "options": [_option(o) for o in g.options.all()],
    }


def _item(i):
    return {
        "id": str(i.id),
        "category_id": str(i.category_id),
        "category_name": i.category.name,
        "name": i.name,
        "description": i.description,
        "price": paise_to_rupees(i.price_paise),
        "image_url": f"/api/v1/public/images/{i.image_id}/" if i.image_id else None,
        "is_available": i.is_available,
        "is_active": i.is_active,
        "sort_order": i.sort_order,
        "modifier_groups": [_group(g) for g in i.modifier_groups.all()],
    }


def _check_select_range(min_select, max_select):
    if min_select > max_select:
        raise ServiceError("INVALID_SELECTION_RANGE", "The minimum choices cannot be more than the maximum.", 422)


# ---------- owner: categories ----------


class CategoryListCreateView(OwnerAPIView):
    def get(self, request):
        categories = Category.objects.filter(restaurant=self.restaurant)
        return Response([_category(c) for c in categories])

    def post(self, request):
        data = CategoryWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        name = data.validated_data["name"].strip()
        if Category.objects.filter(restaurant=self.restaurant, name__iexact=name).exists():
            raise ServiceError("DUPLICATE_CATEGORY", "A category with this name already exists.", 409)
        category = Category.objects.create(
            restaurant=self.restaurant,
            name=name,
            sort_order=data.validated_data["sort_order"],
            is_active=data.validated_data["is_active"],
        )
        return Response(_category(category), status=201)


class CategoryDetailView(OwnerAPIView):
    def patch(self, request, pk):
        category = get_for_restaurant(Category.objects.all(), self.restaurant, pk)
        data = CategoryWriteSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        if "name" in data.validated_data:
            name = data.validated_data["name"].strip()
            clash = Category.objects.filter(restaurant=self.restaurant, name__iexact=name).exclude(pk=category.pk)
            if clash.exists():
                raise ServiceError("DUPLICATE_CATEGORY", "A category with this name already exists.", 409)
            category.name = name
        for field in ("sort_order", "is_active"):
            if field in data.validated_data:
                setattr(category, field, data.validated_data[field])
        category.save()
        return Response(_category(category))


# ---------- owner: items ----------


class ItemListCreateView(OwnerAPIView):
    def get(self, request):
        items = (
            MenuItem.objects.filter(restaurant=self.restaurant)
            .select_related("category")
            .prefetch_related("modifier_groups__options")
        )
        return Response([_item(i) for i in items])

    def post(self, request):
        data = MenuItemWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        category = get_for_restaurant(Category.objects.all(), self.restaurant, data.validated_data["category_id"])
        item = MenuItem.objects.create(
            restaurant=self.restaurant,
            category=category,
            name=data.validated_data["name"].strip(),
            description=data.validated_data["description"].strip(),
            price_paise=rupees_to_paise(data.validated_data["price_rupees"]),
            is_available=data.validated_data["is_available"],
            is_active=data.validated_data["is_active"],
            sort_order=data.validated_data["sort_order"],
        )
        return Response(_item(item), status=201)


class ItemDetailView(OwnerAPIView):
    def patch(self, request, pk):
        item = get_for_restaurant(MenuItem.objects.select_related("category"), self.restaurant, pk)
        data = MenuItemUpdateSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        if "category_id" in values:
            item.category = get_for_restaurant(Category.objects.all(), self.restaurant, values["category_id"])
        if "name" in values:
            item.name = values["name"].strip()
        if "description" in values:
            item.description = values["description"].strip()
        if "price_rupees" in values:
            item.price_paise = rupees_to_paise(values["price_rupees"])
        for field in ("is_available", "is_active", "sort_order"):
            if field in values:
                setattr(item, field, values[field])
        item.save()
        return Response(_item(item))


# ---------- owner: modifiers ----------


class ModifierGroupCreateView(OwnerAPIView):
    def post(self, request, pk):
        item = get_for_restaurant(MenuItem.objects.all(), self.restaurant, pk)
        data = ModifierGroupWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        _check_select_range(values["min_select"], values["max_select"])
        group = ModifierGroup.objects.create(
            menu_item=item,
            name=values["name"].strip(),
            min_select=values["min_select"],
            max_select=values["max_select"],
            is_required=values["is_required"],
            is_active=values["is_active"],
        )
        return Response(_group(group), status=201)


class ModifierGroupDetailView(OwnerAPIView):
    def patch(self, request, pk):
        group = _group_for_restaurant(self.restaurant, pk)
        data = ModifierGroupUpdateSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        new_min = values.get("min_select", group.min_select)
        new_max = values.get("max_select", group.max_select)
        _check_select_range(new_min, new_max)
        if "name" in values:
            group.name = values["name"].strip()
        for field in ("min_select", "max_select", "is_required", "is_active"):
            if field in values:
                setattr(group, field, values[field])
        group.save()
        return Response(_group(group))


class ModifierOptionCreateView(OwnerAPIView):
    def post(self, request, pk):
        group = _group_for_restaurant(self.restaurant, pk)
        data = ModifierOptionWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        option = ModifierOption.objects.create(
            group=group,
            name=values["name"].strip(),
            extra_price_paise=rupees_to_paise(values["extra_price_rupees"]),
            is_available=values["is_available"],
            is_active=values["is_active"],
        )
        return Response(_option(option), status=201)


class ModifierOptionDetailView(OwnerAPIView):
    def patch(self, request, pk):
        option = _option_for_restaurant(self.restaurant, pk)
        data = ModifierOptionUpdateSerializer(data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        if "name" in values:
            option.name = values["name"].strip()
        if "extra_price_rupees" in values:
            option.extra_price_paise = rupees_to_paise(values["extra_price_rupees"])
        for field in ("is_available", "is_active"):
            if field in values:
                setattr(option, field, values[field])
        option.save()
        return Response(_option(option))


def _group_for_restaurant(restaurant, pk):
    group = (
        ModifierGroup.objects.select_related("menu_item")
        .filter(pk=pk, menu_item__restaurant=restaurant)
        .first()
    )
    if group is None:
        raise ServiceError("NOT_FOUND", "Not found.", 404)
    return group


def _option_for_restaurant(restaurant, pk):
    option = (
        ModifierOption.objects.select_related("group__menu_item")
        .filter(pk=pk, group__menu_item__restaurant=restaurant)
        .first()
    )
    if option is None:
        raise ServiceError("NOT_FOUND", "Not found.", 404)
    return option


# ---------- public: read-only menu for a QR token ----------


class PublicMenuView(ServiceAwareAPIView):
    """Customer-facing menu. Read-only. Only active categories, items and options are shown.

    Prices come from the database. The customer app never sends prices back (Phase 4).
    """

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, token):
        qr = resolve_token(token)
        if qr is None:
            raise ServiceError("MENU_NOT_FOUND", "This menu link is not valid.", 404)
        restaurant = qr.restaurant

        categories = []
        for category in Category.objects.filter(restaurant=restaurant, is_active=True):
            items = (
                MenuItem.objects.filter(category=category, is_active=True)
                .prefetch_related("modifier_groups__options")
            )
            visible_items = []
            for item in items:
                groups = []
                for group in item.modifier_groups.all():
                    if not group.is_active:
                        continue
                    options = [
                        {"id": str(o.id), "name": o.name, "extra_price": paise_to_rupees(o.extra_price_paise),
                         "is_available": o.is_available}
                        for o in group.options.all() if o.is_active
                    ]
                    groups.append({
                        "id": str(group.id),
                        "name": group.name,
                        "min_select": group.min_select,
                        "max_select": group.max_select,
                        "is_required": group.is_required,
                        "options": options,
                    })
                visible_items.append({
                    "id": str(item.id),
                    "name": item.name,
                    "description": item.description,
                    "price": paise_to_rupees(item.price_paise),
                    "is_available": item.is_available,
                    "modifier_groups": groups,
                })
            if visible_items:
                categories.append({"id": str(category.id), "name": category.name, "items": visible_items})

        from apps.restaurants import branding as brand

        return Response({
            "restaurant": {
                "branding": brand.public_view(restaurant.branding),
                "name": restaurant.name,
                "description": restaurant.description,
                "enabled_modes": restaurant.enabled_modes,
                "bill_request_enabled": restaurant.bill_request_enabled,
                "accepting_orders": is_accepting_orders(restaurant),
            },
            "categories": categories,
        })
