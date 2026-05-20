"""
Weaviate Schema Definitions for Friday
"""

FRIDAY_OBJECT_SCHEMA = {
    "class": "FridayObject",
    "description": "Indizierte Objekte aus Friday (Tasks, Attachments)",
    "vectorizer": "text2vec-openai",
    "properties": [
        {
            "name": "object_type",
            "dataType": ["text"],
            "description": "task | attachment",
        },
        {
            "name": "object_id",
            "dataType": ["int"],
            "description": "Primary Key in Friday DB",
        },
        {
            "name": "object_url",
            "dataType": ["text"],
            "description": "Direktlink zum Objekt in Friday",
            "tokenization": "field",
        },
        {
            "name": "title",
            "dataType": ["text"],
            "description": "Titel des Objekts",
        },
        {
            "name": "content",
            "dataType": ["text"],
            "description": "Durchsuchbarer Textinhalt",
        },
        {
            "name": "project_name",
            "dataType": ["text"],
            "description": "Name des zugehörigen Projekts",
        },
        {
            "name": "client_name",
            "dataType": ["text"],
            "description": "Name des Mandanten",
        },
        {
            "name": "status",
            "dataType": ["text"],
            "description": "Status des Tasks (nur bei object_type=task)",
        },
        {
            "name": "friday_created_at",
            "dataType": ["date"],
            "description": "Erstellungsdatum in Friday",
        },
    ],
}
