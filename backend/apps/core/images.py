import io

from PIL import Image, UnidentifiedImageError

from apps.core.errors import ServiceError

MAX_BYTES = 2 * 1024 * 1024
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}


def process_image(upload, kind):
    """Check an uploaded picture, shrink it, and re-save it. Only PNG, JPG and WebP are accepted."""
    if upload.size > MAX_BYTES:
        raise ServiceError("IMAGE_TOO_LARGE", "Choose a picture under 2 MB.", 422)
    raw = upload.read()
    try:
        Image.open(io.BytesIO(raw)).verify()
        img = Image.open(io.BytesIO(raw))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ServiceError("IMAGE_INVALID", "Upload a PNG, JPG or WebP picture.", 422)
    if img.format not in ALLOWED_FORMATS:
        raise ServiceError("IMAGE_INVALID", "Upload a PNG, JPG or WebP picture.", 422)

    img.thumbnail((1200, 1200))
    out = io.BytesIO()
    if kind == "LOGO":
        img.convert("RGBA").save(out, "PNG", optimize=True)
        return out.getvalue(), "image/png"
    img.convert("RGB").save(out, "JPEG", quality=85, optimize=True)
    return out.getvalue(), "image/jpeg"
