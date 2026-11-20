from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Check the email settings without printing any secret."

    def handle(self, *args, **options):
        key_set = bool(getattr(settings, "EMAIL_API_KEY", ""))
        sender = getattr(settings, "EMAIL_FROM", "")
        self.stdout.write(f"EMAIL_API_KEY: {'set (hidden)' if key_set else 'MISSING'}")
        self.stdout.write(f"EMAIL_FROM: {sender or 'MISSING'}")
        self.stdout.write(f"OTP_SENDER: {settings.OTP_SENDER}")
        if key_set and sender and "ProviderSender" in settings.OTP_SENDER:
            self.stdout.write("Email is ready. Codes will be sent through the email provider.")
        else:
            self.stdout.write("Email is NOT ready. Check backend/.env (EMAIL_API_KEY, EMAIL_FROM, OTP_SENDER).")
