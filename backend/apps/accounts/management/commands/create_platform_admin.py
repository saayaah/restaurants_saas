import getpass

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.accounts.models import User


class Command(BaseCommand):
    help = "Create a Super Admin account. The password is typed interactively and never stored in plain text."

    def add_arguments(self, parser):
        parser.add_argument("--phone", required=True, help="E.164 format, e.g. +919876543210")
        parser.add_argument("--email", required=True)

    def handle(self, *args, **options):
        if User.objects.filter(phone=options["phone"]).exists():
            raise CommandError("An account with this phone number already exists.")
        password = getpass.getpass("Password: ")
        if len(password) < 10:
            raise CommandError("Password must be at least 10 characters.")
        now = timezone.now()
        User.objects.create_user(
            phone=options["phone"],
            password=password,
            email=options["email"].strip().lower(),
            is_platform_admin=True,
            phone_verified_at=now,
            email_verified_at=now,
        )
        self.stdout.write("Platform administrator created.")
