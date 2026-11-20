"""Restaurant look and feel for the guest pages (Phase 8 step 1).

Only colours and simple choices are stored. Every colour is checked for readable contrast
(WCAG AA: at least 4.5 to 1 for text) against the background the guest will actually see.
"""
import re

from apps.core.errors import ServiceError

HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
TEMPLATES = {"CLASSIC", "MODERN"}
DARK_MODES = {"LIGHT", "DARK", "SYSTEM"}
PRICE_STYLES = {"FULL", "SHORT"}
BACKGROUNDS = {"LIGHT": ["#F5F6F5"], "DARK": ["#111111"], "SYSTEM": ["#F5F6F5", "#111111"]}
TEXT_COLOURS = {"title": "Menu title", "subtitle": "Menu subtitle", "category": "Category heading"}

DEFAULTS = {
    "template": "CLASSIC",
    "dark_mode": "LIGHT",
    "price_style": "FULL",
    "primary": "#287653",
    "title": "#252B29",
    "subtitle": "#252B29",
    "category": "#287653",
    "setup_done": False,
    # Printed table card (13 x 18 cm)
    "frame_background": "#FFFFFF",
    "frame_text": "#0F172A",
    "frame_accent": "#0F172A",
    "frame_style": "CLASSIC",
    "frame_font": "SANS",
    "header_size": "MEDIUM",
    "header_text": "",
    "footer_text": "",
}
FRAME_STYLES = {"CLASSIC", "ROUNDED", "DOUBLE", "RIBBON", "CORNERS"}
FRAME_FONTS = {"SANS", "SERIF"}
HEADER_SIZES = {"SMALL", "MEDIUM", "LARGE"}
TEXT_LIMIT = 60
PLATFORM_FOOTER = "Restaurant SaaS"   # fixed brand line on every card; to be renamed later


def _channel(value):
    c = value / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_colour):
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast(a, b):
    light, dark = sorted([luminance(a), luminance(b)], reverse=True)
    return (light + 0.05) / (dark + 0.05)


def text_on(background):
    """Black or white text, whichever reads better on this button colour."""
    return "#000000" if contrast(background, "#000000") >= contrast(background, "#FFFFFF") else "#FFFFFF"


def merged(stored):
    return {**DEFAULTS, **(stored or {})}


def check_readable(values):
    """Raise LOW_CONTRAST if a text colour would be hard to read in the chosen mode."""
    problems = []
    for key, label in TEXT_COLOURS.items():
        for background in BACKGROUNDS[values["dark_mode"]]:
            ratio = contrast(values[key], background)
            if ratio < 4.5:
                problems.append({
                    "field": key,
                    "message": f"{label} is hard to read on the {'dark' if background == '#111111' else 'light'} "
                               f"background (contrast {ratio:.1f}:1, needs 4.5:1). Choose a stronger colour.",
                })
    if problems:
        raise ServiceError("LOW_CONTRAST", problems[0]["message"], 422, details={"problems": problems})


def check_frame(values):
    """The card's background must let a phone read the QR code, and its text must be readable."""
    if contrast(values["frame_background"], "#000000") < 4.5:
        raise ServiceError("FRAME_TOO_DARK",
                           "The card background is too dark for the QR code to scan. Choose a lighter colour.", 422)
    accent_ratio = contrast(values["frame_accent"], values["frame_background"])
    if accent_ratio < 3.0:
        raise ServiceError("LOW_ACCENT_CONTRAST",
                           f"The accent colour is too close to the card background (contrast {accent_ratio:.1f}:1, needs 3:1).",
                           422)
    ratio = contrast(values["frame_text"], values["frame_background"])
    if ratio < 4.5:
        raise ServiceError("LOW_CONTRAST",
                           f"The card text is hard to read on its background (contrast {ratio:.1f}:1, needs 4.5:1).",
                           422)


def update(stored, changes):
    values = merged(stored)
    for key, value in changes.items():
        if key in ("primary", "title", "subtitle", "category", "frame_background", "frame_text", "frame_accent") and not HEX.match(value):
            raise ServiceError("INVALID_COLOUR", "Pick a colour from the palette.", 422)
        if key == "frame_style" and value not in FRAME_STYLES:
            raise ServiceError("INVALID_CHOICE", "Unknown frame style.", 422)
        if key == "frame_font" and value not in FRAME_FONTS:
            raise ServiceError("INVALID_CHOICE", "Unknown font.", 422)
        if key == "header_size" and value not in HEADER_SIZES:
            raise ServiceError("INVALID_CHOICE", "Unknown header size.", 422)
        if key in ("header_text", "footer_text"):
            value = (value or "").strip()
            if len(value) > TEXT_LIMIT:
                raise ServiceError("TEXT_TOO_LONG", f"Keep this text under {TEXT_LIMIT} characters.", 422)
        if key == "template" and value not in TEMPLATES:
            raise ServiceError("INVALID_CHOICE", "Unknown template.", 422)
        if key == "dark_mode" and value not in DARK_MODES:
            raise ServiceError("INVALID_CHOICE", "Unknown dark mode setting.", 422)
        if key == "price_style" and value not in PRICE_STYLES:
            raise ServiceError("INVALID_CHOICE", "Unknown price style.", 422)
        values[key] = value
    check_readable(values)
    check_frame(values)
    return values


def public_view(stored):
    values = merged(stored)
    return {
        "template": values["template"],
        "dark_mode": values["dark_mode"],
        "price_style": values["price_style"],
        "primary": values["primary"],
        "primary_text": text_on(values["primary"]),
        "title": values["title"],
        "subtitle": values["subtitle"],
        "category": values["category"],
        "background": "#111111" if values["dark_mode"] == "DARK" else "#F5F6F5",
        "frame_background": values["frame_background"],
        "frame_text": values["frame_text"],
        "frame_accent": values["frame_accent"],
        "frame_style": values["frame_style"],
        "frame_font": values["frame_font"],
        "header_size": values["header_size"],
        "header_text": values["header_text"],
        "footer_text": values["footer_text"],
        "platform_footer": PLATFORM_FOOTER,
        "logo_url": f"/api/v1/public/images/{values['logo_id']}/" if values.get("logo_id") else None,
        "background_image_url": f"/api/v1/public/images/{values['background_id']}/" if values.get("background_id") else None,
    }
