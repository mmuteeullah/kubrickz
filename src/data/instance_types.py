"""Instance type data management."""

import json
from pathlib import Path
from typing import Optional


# Default path to instance type data
DATA_DIR = Path(__file__).parent.parent.parent / "data"


def get_instance_types(provider: str = "gcp") -> list[dict]:
    """Get instance types for a cloud provider.

    Args:
        provider: Cloud provider (gcp, aws, azure)

    Returns:
        List of instance type definitions
    """
    file_path = DATA_DIR / f"{provider}_instances.json"

    if not file_path.exists():
        return []

    try:
        with open(file_path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


def get_instance_type(provider: str, name: str) -> Optional[dict]:
    """Get a specific instance type by name.

    Args:
        provider: Cloud provider
        name: Instance type name (e.g., "n2-standard-8")

    Returns:
        Instance type definition or None
    """
    instances = get_instance_types(provider)

    for instance in instances:
        if instance.get("name") == name:
            return instance

    return None


def search_instance_types(
    provider: str,
    min_cpu: Optional[int] = None,
    min_memory_gb: Optional[int] = None,
    max_cpu: Optional[int] = None,
    max_memory_gb: Optional[int] = None,
    family: Optional[str] = None
) -> list[dict]:
    """Search instance types by criteria.

    Args:
        provider: Cloud provider
        min_cpu: Minimum vCPUs
        min_memory_gb: Minimum memory in GB
        max_cpu: Maximum vCPUs
        max_memory_gb: Maximum memory in GB
        family: Instance family (e.g., "n2", "e2")

    Returns:
        List of matching instance types
    """
    instances = get_instance_types(provider)
    results = []

    for instance in instances:
        vcpu = instance.get("vcpu", 0)
        memory_gb = instance.get("memory_gb", 0)
        inst_family = instance.get("family", "")

        if min_cpu is not None and vcpu < min_cpu:
            continue
        if max_cpu is not None and vcpu > max_cpu:
            continue
        if min_memory_gb is not None and memory_gb < min_memory_gb:
            continue
        if max_memory_gb is not None and memory_gb > max_memory_gb:
            continue
        if family is not None and inst_family != family:
            continue

        results.append(instance)

    return results
