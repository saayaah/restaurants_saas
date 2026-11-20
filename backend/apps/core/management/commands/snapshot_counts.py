from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    """Print the row count of every table. Run before and after a migration and compare the two outputs.
    A table that does not exist yet (for example, a new model before its migration is run) is reported, not counted."""

    help = "Print the row count of every model, to compare before and after a migration."

    def handle(self, *args, **options):
        existing = set(connection.introspection.table_names())
        models = sorted(apps.get_models(), key=lambda m: m._meta.label)
        for model in models:
            if model._meta.db_table not in existing:
                self.stdout.write(f"{model._meta.label}\tTABLE NOT CREATED YET")
                continue
            self.stdout.write(f"{model._meta.label}\t{model.objects.count()}")
