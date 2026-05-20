"""
Weaviate Schema Management
"""
from .client import get_weaviate_client
from .definitions import FRIDAY_OBJECT_SCHEMA


def ensure_schema():
    """
    Stellt sicher dass das FridayObject Schema in Weaviate existiert.
    Idempotent — sicher mehrfach aufrufbar.
    """
    client = get_weaviate_client()

    if not client.collections.exists("FridayObject"):
        client.collections.create_from_dict(FRIDAY_OBJECT_SCHEMA)
        return True  # neu erstellt

    return False  # bereits vorhanden


def delete_schema():
    """
    Schema löschen — nur für Entwicklung/Reset.
    """
    client = get_weaviate_client()
    if client.collections.exists("FridayObject"):
        client.collections.delete("FridayObject")
