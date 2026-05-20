"""
Management Command: weaviate_init_schema
Initialisiert das Weaviate Schema für Friday.
"""
from django.core.management.base import BaseCommand
from apps.search.schema import ensure_schema
from apps.search.client import is_weaviate_available


class Command(BaseCommand):
    help = 'Initialisiert das Weaviate Schema für Friday'

    def handle(self, *args, **options):
        if not is_weaviate_available():
            self.stderr.write(self.style.ERROR('❌ Weaviate nicht erreichbar.'))
            return

        created = ensure_schema()
        if created:
            self.stdout.write(self.style.SUCCESS('✓ Schema FridayObject angelegt.'))
        else:
            self.stdout.write(self.style.SUCCESS('✓ Schema FridayObject bereits vorhanden.'))
