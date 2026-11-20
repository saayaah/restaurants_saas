from django.db import transaction
from django.http import Http404, HttpResponse
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response

from apps.core.errors import ServiceError
from apps.restaurants.base import OwnerAPIView

from .images import process_image
from .models import StoredImage


class RestaurantImageUploadView(OwnerAPIView):
    """Owner uploads a logo, a background or a dish photo. A logo or background is set on the restaurant's look."""

    parser_classes = [MultiPartParser]

    def post(self, request):
        kind = str(request.data.get("kind", ""))
        upload = request.FILES.get("file")
        if kind not in ("LOGO", "BACKGROUND", "ITEM") or upload is None:
            raise ServiceError("INVALID_UPLOAD", "Choose a logo, background or dish photo, and a picture file.", 422)
        item = None
        if kind == "ITEM":
            from apps.menu.models import MenuItem

            item = MenuItem.objects.filter(pk=request.data.get("item_id"), restaurant=self.restaurant).first()
            if item is None:
                raise ServiceError("NOT_FOUND", "Dish not found.", 404)
        data, content_type = process_image(upload, kind)
        with transaction.atomic():
            image = StoredImage.objects.create(restaurant=self.restaurant, kind=kind,
                                               content_type=content_type, data=data)
            if kind in ("LOGO", "BACKGROUND"):
                from apps.restaurants.models import Restaurant

                key = "logo_id" if kind == "LOGO" else "background_id"
                locked = Restaurant.objects.select_for_update().get(pk=self.restaurant.pk)
                locked.branding = {**(locked.branding or {}), key: str(image.id)}
                locked.save(update_fields=["branding", "updated_at"])
            if item is not None:
                item.image_id = image.id
                item.save(update_fields=["image_id", "updated_at"])
        return Response({"id": str(image.id), "url": f"/api/v1/public/images/{image.id}/"}, status=201)


def public_image(request, pk):
    """Pictures are public on purpose: guests see the menu, logo and dish photos. Only unguessable ids are used."""
    image = StoredImage.objects.filter(pk=pk).first()
    if image is None:
        raise Http404("Picture not found.")
    response = HttpResponse(bytes(image.data), content_type=image.content_type)
    response["Cache-Control"] = "public, max-age=86400"
    return response
