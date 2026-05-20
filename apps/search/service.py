"""
Weaviate Core Service
Zentrale Service-Klasse für alle Weaviate-Operationen.
"""
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional

from django.conf import settings
from .client import get_weaviate_client, is_weaviate_available

logger = logging.getLogger(__name__)


class WeaviateService:
    """
    Zentraler Service für Weaviate-Operationen.
    Alle Methoden sind defensiv — keine Exception propagiert
    wenn Weaviate nicht erreichbar ist.
    """

    COLLECTION = "FridayObject"

    # ── Upsert ────────────────────────────────────────────────────

    @classmethod
    def upsert(
        cls,
        object_type: str,
        object_id: int,
        object_url: str,
        title: str,
        content: str,
        project_name: str = '',
        client_name: str = '',
        status: str = '',
        created_at: Optional[datetime] = None,
    ) -> Optional[str]:
        """
        Erstellt oder aktualisiert ein FridayObject in Weaviate.
        Gibt die Weaviate UUID zurück oder None bei Fehler.

        Verwendet deterministischen UUID aus object_type + object_id
        damit dasselbe Objekt immer dieselbe UUID hat (Upsert).
        """
        if not is_weaviate_available():
            logger.warning('Weaviate nicht erreichbar — upsert übersprungen')
            return None

        try:
            client = get_weaviate_client()
            collection = client.collections.get(cls.COLLECTION)

            # Deterministischer UUID
            weaviate_uuid = cls._make_uuid(object_type, object_id)

            properties = {
                'object_type': object_type,
                'object_id': object_id,
                'object_url': object_url,
                'title': title or '',
                'content': content or '',
                'project_name': project_name or '',
                'client_name': client_name or '',
                'status': status or '',
                'friday_created_at': (created_at or datetime.now(timezone.utc)).isoformat(),
            }

            # Upsert via insert
            collection.data.insert(
                properties=properties,
                uuid=weaviate_uuid,
            )

            return str(weaviate_uuid)

        except Exception as e:
            logger.error(f'Weaviate upsert failed for {object_type}:{object_id}: {e}')
            return None

    # ── Delete ────────────────────────────────────────────────────

    @classmethod
    def delete(cls, object_type: str, object_id: int) -> bool:
        """
        Löscht ein FridayObject aus Weaviate.
        Gibt True zurück wenn erfolgreich.
        """
        if not is_weaviate_available():
            return False

        try:
            client = get_weaviate_client()
            collection = client.collections.get(cls.COLLECTION)
            weaviate_uuid = cls._make_uuid(object_type, object_id)
            collection.data.delete_by_id(weaviate_uuid)
            return True
        except Exception as e:
            logger.error(f'Weaviate delete failed for {object_type}:{object_id}: {e}')
            return False

    # ── Search ────────────────────────────────────────────────────

    @classmethod
    def search(
        cls,
        query: str,
        object_type: Optional[str] = None,
        limit: int = 20,
    ) -> list[dict]:
        """
        Semantische Suche in Weaviate.
        Gibt Liste von Treffern mit Relevanz-Score zurück.

        object_type: 'task' | 'attachment' | None (alle)
        """
        if not is_weaviate_available():
            return []

        try:
            client = get_weaviate_client()
            collection = client.collections.get(cls.COLLECTION)

            # Filter nach object_type wenn angegeben
            filters = None
            if object_type:
                from weaviate.classes.query import Filter
                filters = Filter.by_property('object_type').equal(object_type)

            results = collection.query.near_text(
                query=query,
                limit=limit,
                filters=filters,
                return_metadata=['distance', 'score'],
            )

            hits = []
            for obj in results.objects:
                hits.append({
                    'object_type': obj.properties.get('object_type'),
                    'object_id': obj.properties.get('object_id'),
                    'object_url': obj.properties.get('object_url'),
                    'title': obj.properties.get('title'),
                    'content': obj.properties.get('content', '')[:200],
                    'project_name': obj.properties.get('project_name'),
                    'client_name': obj.properties.get('client_name'),
                    'status': obj.properties.get('status'),
                    'score': round(1 - (obj.metadata.distance or 0), 3),
                    'distance': obj.metadata.distance,
                })

            return hits

        except Exception as e:
            logger.error(f'Weaviate search failed for query "{query}": {e}')
            return []

    # ── Status ───────────────────────────────────────────────────

    @classmethod
    def exists(cls, object_type: str, object_id: int) -> bool:
        """
        Prüft ob ein Objekt in Weaviate vorhanden ist.
        """
        if not is_weaviate_available():
            return False
        try:
            client = get_weaviate_client()
            collection = client.collections.get(cls.COLLECTION)
            weaviate_uuid = cls._make_uuid(object_type, object_id)
            obj = collection.query.fetch_object_by_id(weaviate_uuid)
            return obj is not None
        except Exception:
            return False

    @classmethod
    def get_stats(cls) -> dict:
        """
        Gibt Statistiken über den Weaviate-Index zurück.
        """
        if not is_weaviate_available():
            return {'available': False}
        try:
            client = get_weaviate_client()
            collection = client.collections.get(cls.COLLECTION)
            count = collection.aggregate.over_all(total_count=True)
            return {
                'available': True,
                'total_count': count.total_count,
            }
        except Exception as e:
            return {'available': True, 'error': str(e)}

    # ── Helpers ───────────────────────────────────────────────────

    @staticmethod
    def _make_uuid(object_type: str, object_id: int) -> uuid.UUID:
        """
        Deterministischer UUID aus object_type + object_id.
        Gleicher Input → gleicher UUID → Upsert funktioniert.
        """
        namespace = uuid.UUID('6ba7b810-9dad-11d1-80b4-00c04fd430c8')
        return uuid.uuid5(namespace, f'{object_type}:{object_id}')
