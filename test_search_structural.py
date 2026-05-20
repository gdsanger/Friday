#!/usr/bin/env python
"""
Structural tests for Weaviate search service - verify code structure without Weaviate connection.
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
os.environ['FIELD_ENCRYPTION_KEY'] = '9RpaVfMK_6gwyMBlycIzeKORhY5_iBCh53-uL4eK74I='
django.setup()

from apps.search.service import WeaviateService
from apps.search.client import get_weaviate_client, is_weaviate_available
from apps.search.schema import ensure_schema, delete_schema
from apps.search.definitions import FRIDAY_OBJECT_SCHEMA


def test_imports():
    """Test all imports work correctly"""
    print("Testing imports...")
    assert WeaviateService is not None
    assert get_weaviate_client is not None
    assert is_weaviate_available is not None
    assert ensure_schema is not None
    assert delete_schema is not None
    assert FRIDAY_OBJECT_SCHEMA is not None
    print("✓ All imports successful")


def test_weaviate_service_methods():
    """Test WeaviateService has all required methods"""
    print("\nTesting WeaviateService methods...")
    methods = [
        'upsert',
        'delete',
        'search',
        'exists',
        'get_stats',
        '_make_uuid',
    ]
    for method in methods:
        assert hasattr(WeaviateService, method), f"Missing method: {method}"
        print(f"  ✓ {method}")
    print("✓ All required methods exist")


def test_weaviate_service_constants():
    """Test WeaviateService has required constants"""
    print("\nTesting WeaviateService constants...")
    assert hasattr(WeaviateService, 'COLLECTION')
    assert WeaviateService.COLLECTION == 'FridayObject'
    print("  ✓ COLLECTION = 'FridayObject'")
    print("✓ All constants defined correctly")


def test_schema_definition():
    """Test FRIDAY_OBJECT_SCHEMA structure"""
    print("\nTesting schema definition...")
    assert 'class' in FRIDAY_OBJECT_SCHEMA
    assert FRIDAY_OBJECT_SCHEMA['class'] == 'FridayObject'
    assert 'properties' in FRIDAY_OBJECT_SCHEMA

    properties = FRIDAY_OBJECT_SCHEMA['properties']
    required_properties = [
        'object_type',
        'object_id',
        'object_url',
        'title',
        'content',
        'project_name',
        'client_name',
        'status',
        'friday_created_at',
    ]

    property_names = [p['name'] for p in properties]
    for prop_name in required_properties:
        assert prop_name in property_names, f"Missing property: {prop_name}"
        print(f"  ✓ {prop_name}")

    print("✓ Schema definition is complete")


def test_client_functions():
    """Test client functions exist"""
    print("\nTesting client functions...")
    assert callable(get_weaviate_client)
    assert callable(is_weaviate_available)
    print("  ✓ get_weaviate_client")
    print("  ✓ is_weaviate_available")
    print("✓ Client functions available")


def test_schema_functions():
    """Test schema management functions exist"""
    print("\nTesting schema management functions...")
    assert callable(ensure_schema)
    assert callable(delete_schema)
    print("  ✓ ensure_schema")
    print("  ✓ delete_schema")
    print("✓ Schema management functions available")


def test_management_commands():
    """Test management commands exist"""
    print("\nTesting management commands...")

    try:
        from apps.search.management.commands.weaviate_init_schema import Command as InitCommand
        assert hasattr(InitCommand, 'handle')
        print("  ✓ weaviate_init_schema command")
    except ImportError as e:
        print(f"  ✗ weaviate_init_schema command: {e}")
        raise

    try:
        from apps.search.management.commands.weaviate_status import Command as StatusCommand
        assert hasattr(StatusCommand, 'handle')
        print("  ✓ weaviate_status command")
    except ImportError as e:
        print(f"  ✗ weaviate_status command: {e}")
        raise

    print("✓ All management commands available")


def test_app_config():
    """Test app is properly configured"""
    print("\nTesting app configuration...")
    from django.apps import apps

    app_config = apps.get_app_config('search')
    assert app_config is not None
    assert app_config.name == 'apps.search'
    print("  ✓ App registered in INSTALLED_APPS")
    print("  ✓ App name: apps.search")
    print("✓ App configuration correct")


def test_settings():
    """Test Weaviate settings are defined"""
    print("\nTesting settings...")
    from django.conf import settings

    assert hasattr(settings, 'WEAVIATE_URL')
    assert hasattr(settings, 'WEAVIATE_API_KEY')
    print(f"  ✓ WEAVIATE_URL: {settings.WEAVIATE_URL}")
    print(f"  ✓ WEAVIATE_API_KEY: {'<set>' if settings.WEAVIATE_API_KEY else '<empty>'}")
    print("✓ Settings configured")


def test_uuid_generation():
    """Test deterministic UUID generation"""
    print("\nTesting UUID generation...")
    import uuid

    uuid1 = WeaviateService._make_uuid('task', 123)
    uuid2 = WeaviateService._make_uuid('task', 123)
    uuid3 = WeaviateService._make_uuid('task', 456)

    assert isinstance(uuid1, uuid.UUID)
    assert uuid1 == uuid2, "UUIDs should be deterministic"
    assert uuid1 != uuid3, "Different IDs should generate different UUIDs"
    print("  ✓ UUID generation is deterministic")
    print("  ✓ Different inputs generate different UUIDs")
    print("✓ UUID generation working correctly")


def run_all_tests():
    """Run all structural tests"""
    print("=" * 60)
    print("WEAVIATE SEARCH SERVICE - STRUCTURAL TESTS")
    print("=" * 60)

    tests = [
        test_imports,
        test_weaviate_service_methods,
        test_weaviate_service_constants,
        test_schema_definition,
        test_client_functions,
        test_schema_functions,
        test_management_commands,
        test_app_config,
        test_settings,
        test_uuid_generation,
    ]

    passed = 0
    failed = 0

    for test_func in tests:
        try:
            test_func()
            passed += 1
        except AssertionError as e:
            print(f"\n✗ FAILED: {test_func.__name__}")
            print(f"  Error: {e}")
            failed += 1
        except Exception as e:
            print(f"\n✗ ERROR: {test_func.__name__}")
            print(f"  Error: {e}")
            failed += 1

    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)

    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
