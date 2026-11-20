"""Pluggable delivery of verification codes.

The active sender is chosen by settings.OTP_SENDER. Production must use a real
provider (D-005). Nothing here ever returns a code to an API caller.
"""
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.utils.module_loading import import_string

from apps.core.errors import ServiceError

from .phone import mask_email, mask_phone

logger = logging.getLogger(__name__)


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


def _provider_reason(exc):
    """Brevo's short message, without anything secret. The key is never in the response body."""
    try:
        body = json.loads(exc.read().decode("utf-8"))
        message = str(body.get("message") or body.get("code") or "no message")
    except Exception:
        message = "no readable message"
    return message[:200]


class BrevoEmailSender:
    """Sends email codes through Brevo's transactional email API (D-005 for email).

    The key and sender address come from backend/.env. The key is sent only in the request header,
    and it is never printed, logged or returned to a caller.
    """

    URL = "https://api.brevo.com/v3/smtp/email"
    TIMEOUT_SECONDS = 10

    def send(self, channel, destination, code):
        api_key = getattr(settings, "EMAIL_API_KEY", "")
        sender_address = getattr(settings, "EMAIL_FROM", "")
        if not api_key or not sender_address:
            raise ServiceError("DELIVERY_NOT_CONFIGURED", "Verification messages are not configured yet. Please try again later.", 503)

        body = {
            "sender": {"email": sender_address, "name": getattr(settings, "EMAIL_FROM_NAME", "Restaurant SaaS")},
            "to": [{"email": destination}],
            "subject": "Your verification code",
            "textContent": (
                f"Your verification code is {code}.\n\n"
                "It expires in 5 minutes. If you did not ask for this, you can ignore this email."
            ),
        }
        request = urllib.request.Request(
            self.URL,
            data=json.dumps(body).encode("utf-8"),
            headers={"api-key": api_key, "content-type": "application/json", "accept": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.TIMEOUT_SECONDS) as response:
                response.read()
        except urllib.error.HTTPError as exc:
            # Log the provider's reason (short, and never the key or the code) so the cause is visible.
            reason = _provider_reason(exc)
            logger.warning("Email provider refused a verification email (HTTP %s): %s", exc.code, reason)
            print(f"Email provider refused a verification email (HTTP {exc.code}): {reason}")
            raise ServiceError("DELIVERY_FAILED", "We could not send the code. Please try again.", 503)
        except (urllib.error.URLError, TimeoutError):
            logger.warning("Email provider could not be reached")
            raise ServiceError("DELIVERY_FAILED", "We could not send the code. Please try again.", 503)


class ProviderSender:
    """Production router: email goes to the email provider, SMS to the SMS setting (SMS_SENDER)."""

    def send(self, channel, destination, code):
        if channel == "EMAIL":
            BrevoEmailSender().send(channel, destination, code)
        else:
            import_string(getattr(settings, "SMS_SENDER", "apps.accounts.delivery.DisabledSender"))().send(channel, destination, code)


def send_code(channel, destination, code):
    sender = import_string(settings.OTP_SENDER)()
    sender.send(channel, destination, code)
