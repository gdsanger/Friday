"""
Management Command: weaviate_status
Zeigt Weaviate Status und Index-Statistiken.
"""
from django.core.management.base import BaseCommand
from apps.search.service import WeaviateService
from apps.search.client import is_weaviate_available


class Command(BaseCommand):
    help = 'Zeigt Weaviate Status und Index-Statistiken'

    def handle(self, *args, **options):
        if not is_weaviate_available():
            self.stderr.write(self.style.ERROR('❌ Weaviate nicht erreichbar.'))
            return

        stats = WeaviateService.get_stats()
        self.stdout.write(self.style.SUCCESS('✓ Weaviate verfügbar'))
        self.stdout.write(f'  Indizierte Objekte: {stats.get("total_count", "?")}')
