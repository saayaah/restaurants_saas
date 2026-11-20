from django.core.management.base import BaseCommand

from apps.commissions.services import generate_statements


class Command(BaseCommand):
    help = "Issue last week's commission statements (Monday to Sunday). Run once a week, e.g. Monday morning."

    def handle(self, *args, **options):
        created = generate_statements()
        self.stdout.write(f"Issued {created} statement(s).")
