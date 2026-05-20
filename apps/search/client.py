"""
Weaviate Client Management — Singleton Pattern
"""
import weaviate
from django.conf import settings
import threading

_client = None
_lock = threading.Lock()


def get_weaviate_client() -> weaviate.WeaviateClient:
    """
    Gibt einen Weaviate-Client zurück (Singleton).
    Thread-safe.
    """
    global _client

    if _client is not None:
        try:
            _client.is_ready()
            return _client
        except Exception:
            _client = None

    with _lock:
        if _client is None:
            _client = _connect()
    return _client


def _connect() -> weaviate.WeaviateClient:
    """
    Erstellt eine neue Weaviate-Verbindung.
    """
    api_key = settings.WEAVIATE_API_KEY

    if api_key:
        auth = weaviate.auth.AuthApiKey(api_key=api_key)
        client = weaviate.connect_to_custom(
            http_host=settings.WEAVIATE_URL.replace('http://', '').replace('https://', '').split(':')[0],
            http_port=int(settings.WEAVIATE_URL.split(':')[-1]),
            http_secure=settings.WEAVIATE_URL.startswith('https'),
            auth_credentials=auth,
        )
    else:
        client = weaviate.connect_to_local(
            host=settings.WEAVIATE_URL.replace('http://', '').replace('https://', '').split(':')[0],
            port=int(settings.WEAVIATE_URL.split(':')[-1]),
        )

    return client


def is_weaviate_available() -> bool:
    """
    Prüft ob Weaviate erreichbar ist. Sicher aufzurufen.
    """
    try:
        client = get_weaviate_client()
        return client.is_ready()
    except Exception:
        return False
