"""
Disk-first schema loaders for versioned A2UI UI catalogs and standard server-to-client definitions.
"""

import os
import json
from typing import Dict, Any, Optional

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA_DIR = os.path.join(PROJECT_ROOT, "app", "catalog_schemas")


def load_catalog_schema(version: str = "0.8", catalog_name: str = "field_safety_catalog.json") -> Dict[str, Any]:
    """Load a versioned JSON schema catalog from local disk bundle."""
    target_path = os.path.join(SCHEMA_DIR, version, catalog_name)
    if os.path.exists(target_path):
        with open(target_path, "r", encoding="utf-8") as f:
            return json.load(f)
    raise FileNotFoundError(f"Catalog schema not found: {target_path}")


def get_available_schema_versions() -> list[str]:
    """Return list of available schema versions in local bundle."""
    if not os.path.exists(SCHEMA_DIR):
        return []
    return [d for d in os.listdir(SCHEMA_DIR) if os.path.isdir(os.path.join(SCHEMA_DIR, d))]
