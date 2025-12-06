"""DaemonSet and system pod templates."""

import json
from pathlib import Path
from typing import Optional

from ..models.pod import Pod, PodType


# Default path to template data
DATA_DIR = Path(__file__).parent.parent.parent / "data"


# Built-in DaemonSet templates
BUILTIN_DAEMONSET_TEMPLATES = [
    {
        "name": "kube-proxy",
        "namespace": "kube-system",
        "cpu_request": "100m",
        "memory_request": "128Mi",
        "description": "Kubernetes network proxy",
        "category": "system",
    },
    {
        "name": "fluentd",
        "namespace": "kube-system",
        "cpu_request": "100m",
        "memory_request": "200Mi",
        "description": "Log collection agent",
        "category": "logging",
    },
    {
        "name": "fluent-bit",
        "namespace": "kube-system",
        "cpu_request": "50m",
        "memory_request": "64Mi",
        "description": "Lightweight log processor",
        "category": "logging",
    },
    {
        "name": "datadog-agent",
        "namespace": "datadog",
        "cpu_request": "200m",
        "memory_request": "256Mi",
        "description": "Datadog monitoring agent",
        "category": "monitoring",
    },
    {
        "name": "node-exporter",
        "namespace": "monitoring",
        "cpu_request": "100m",
        "memory_request": "64Mi",
        "description": "Prometheus node metrics exporter",
        "category": "monitoring",
    },
    {
        "name": "calico-node",
        "namespace": "kube-system",
        "cpu_request": "250m",
        "memory_request": "256Mi",
        "description": "Calico CNI networking",
        "category": "networking",
    },
    {
        "name": "cilium-agent",
        "namespace": "kube-system",
        "cpu_request": "100m",
        "memory_request": "256Mi",
        "description": "Cilium CNI networking",
        "category": "networking",
    },
    {
        "name": "csi-node-driver",
        "namespace": "kube-system",
        "cpu_request": "10m",
        "memory_request": "32Mi",
        "description": "CSI storage driver",
        "category": "storage",
    },
    {
        "name": "gke-metadata-server",
        "namespace": "kube-system",
        "cpu_request": "100m",
        "memory_request": "100Mi",
        "description": "GKE metadata server (Workload Identity)",
        "category": "gcp",
    },
    {
        "name": "aws-node",
        "namespace": "kube-system",
        "cpu_request": "25m",
        "memory_request": "64Mi",
        "description": "AWS VPC CNI plugin",
        "category": "aws",
    },
]


def get_daemonset_templates(category: Optional[str] = None) -> list[dict]:
    """Get DaemonSet templates.

    Args:
        category: Filter by category (system, logging, monitoring, networking, storage, gcp, aws)

    Returns:
        List of template definitions
    """
    # Try to load from file first
    templates = _load_templates_from_file()

    # Fall back to built-in if file not found
    if not templates:
        templates = BUILTIN_DAEMONSET_TEMPLATES.copy()

    if category:
        templates = [t for t in templates if t.get("category") == category]

    return templates


def _load_templates_from_file() -> list[dict]:
    """Load templates from JSON file."""
    file_path = DATA_DIR / "daemonset_templates.json"

    if not file_path.exists():
        return []

    try:
        with open(file_path, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


def create_pod_from_template(template_name: str) -> Optional[Pod]:
    """Create a Pod object from a template.

    Args:
        template_name: Name of the template

    Returns:
        Pod object or None if template not found
    """
    templates = get_daemonset_templates()

    for template in templates:
        if template.get("name") == template_name:
            data = template.copy()
            data["type"] = "daemonset"
            return Pod.from_dict(data)

    return None


def get_template_categories() -> list[str]:
    """Get list of available template categories."""
    templates = get_daemonset_templates()
    categories = set(t.get("category", "other") for t in templates)
    return sorted(categories)
