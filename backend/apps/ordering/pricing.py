"""Server-side cart pricing. The browser's totals are never trusted (D-016 rules, Phase 4 spec)."""
from dataclasses import dataclass, field

from apps.core.errors import ServiceError
from apps.menu.models import MenuItem, ModifierOption

MAX_LINES = 30
MAX_QUANTITY = 20


@dataclass
class PricedOption:
    option: ModifierOption
    price_paise: int


@dataclass
class PricedLine:
    item: MenuItem
    quantity: int
    notes: str
    options: list = field(default_factory=list)
    unit_paise: int = 0

    @property
    def line_paise(self):
        return self.unit_paise * self.quantity


def price_cart(*, restaurant, lines):
    """lines: list of dicts with menu_item_id, quantity, notes, option_ids.

    Returns (priced_lines, subtotal_paise). Raises CART_INVALID with a list of issues.
    """
    if not lines or len(lines) > MAX_LINES:
        raise ServiceError("CART_INVALID", f"A cart needs between 1 and {MAX_LINES} lines.", 422)

    wanted_ids = {line["menu_item_id"] for line in lines}
    items = {
        item.id: item
        for item in MenuItem.objects.filter(restaurant=restaurant, id__in=wanted_ids)
        .select_related("category")
        .prefetch_related("modifier_groups__options")
    }

    issues = []
    priced = []
    for line in lines:
        item = items.get(line["menu_item_id"])
        if item is None or not item.is_active or not item.category.is_active or not item.is_available:
            issues.append({
                "menu_item_id": str(line["menu_item_id"]),
                "code": "ITEM_UNAVAILABLE",
                "message": "This item is not available right now.",
            })
            continue

        option_ids = list(dict.fromkeys(line.get("option_ids", [])))
        options_by_id = {}
        for group in item.modifier_groups.all():
            for option in group.options.all():
                options_by_id[option.id] = (group, option)

        valid = True
        selected_by_group = {}
        priced_options = []
        for option_id in option_ids:
            pair = options_by_id.get(option_id)
            if pair is None:
                issues.append({"menu_item_id": str(item.id), "code": "INVALID_OPTION",
                               "message": "One of the chosen options does not belong to this item."})
                valid = False
                continue
            group, option = pair
            if not (group.is_active and option.is_active and option.is_available):
                issues.append({"menu_item_id": str(item.id), "code": "OPTION_UNAVAILABLE",
                               "message": f"'{option.name}' is not available right now."})
                valid = False
                continue
            selected_by_group.setdefault(group.id, []).append(option)
            priced_options.append(PricedOption(option=option, price_paise=option.extra_price_paise))

        for group in item.modifier_groups.all():
            if not group.is_active:
                continue
            chosen = len(selected_by_group.get(group.id, []))
            required_min = max(group.min_select, 1 if group.is_required else 0)
            if chosen < required_min:
                issues.append({"menu_item_id": str(item.id), "code": "SELECTION_REQUIRED",
                               "message": f"Choose at least {required_min} for '{group.name}'."})
                valid = False
            if chosen > group.max_select:
                issues.append({"menu_item_id": str(item.id), "code": "TOO_MANY_CHOICES",
                               "message": f"Choose at most {group.max_select} for '{group.name}'."})
                valid = False

        if not valid:
            continue

        line_obj = PricedLine(
            item=item,
            quantity=line["quantity"],
            notes=line.get("notes", "") or "",
            options=priced_options,
            unit_paise=item.price_paise + sum(o.price_paise for o in priced_options),
        )
        priced.append(line_obj)

    if issues:
        raise ServiceError("CART_INVALID", "Some items in your cart need attention.", 422, details={"issues": issues})

    subtotal = sum(line.line_paise for line in priced)
    return priced, subtotal
