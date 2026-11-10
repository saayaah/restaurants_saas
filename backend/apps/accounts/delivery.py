"""Pluggable delivery of verification codes.

The active sender is chosen by settings.OTP_SENDER. Production must use a real
provider (D-005). Nothing here ever returns a code to an API caller.
"""
from django.conf import settings
from django.utils.module_loading import import_string

from apps.core.errors import ServiceError

from .phone import mask_email, mask_phone


def _mask(channel, destination):
    return mask_email(destination) if channel == "EMAIL" else mask_phone(destination)


class DisabledSender:
    """Default. Refuses to send, so a missing provider cannot silently lose codes."""

    def send(self, channel, destination, code):
        raise ServiceError(
            "DELIVERY_NOT_CONFIGURED",
            "Verification messages are not configured yet. Please try again later.",
            503,
        )


class ConsoleSender:
    """DEVELOPMENT ONLY. Prints the code to the terminal. Refused unless DEBUG is on.

    This is the single exception to 'never log OTPs'. It must never be used in production.
    """

    def send(self, channel, destination, code):
        if not settings.DEBUG:
            raise ServiceError("DELIVERY_NOT_CONFIGURED", "Verification messages are not configured.", 503)
        print(f"[DEV ONLY - NOT FOR PRODUCTION] {channel} code for {_mask(channel, destination)}: {code}")


class MemorySender:
    """Test sender. Keeps codes in memory so tests can read them. Never used in production."""

    sent = []

    def send(self, channel, destination, code):
        MemorySender.sent.append({"channel": channel, "destination": destination, "code": code})


def send_code(channel, destination, code):
    sender = import_string(settings.OTP_SENDER)()
    sender.send(channel, destination, code)
