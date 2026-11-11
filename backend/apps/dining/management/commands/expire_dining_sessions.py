from django.core.management.base import BaseCommand

from apps.dining.services import expire_idle_sessions


class Command(BaseCommand):
    help = "Close dining sessions idle for 24 hours and remove their identity and token hashes (D-029, D-051)."

    def handle(self, *args, **options):
        closed = expire_idle_sessions()
        self.stdout.write(f"Expired {closed} idle session(s).")
