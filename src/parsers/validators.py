"""Input validation for pod and node data."""

from typing import Optional
import re


class ValidationError(Exception):
    """Raised when validation fails."""

    pass


def validate_pod_data(data: dict) -> list[str]:
    """Validate pod input data.

    Returns list of error messages (empty if valid).
    """
    errors = []

    # Required fields
    if not data.get("name"):
        errors.append("Pod name is required")

    # CPU validation
    cpu_request = data.get("cpu_request")
    if cpu_request:
        if not is_valid_cpu(cpu_request):
            errors.append(f"Invalid CPU request format: {cpu_request}")

    cpu_limit = data.get("cpu_limit")
    if cpu_limit:
        if not is_valid_cpu(cpu_limit):
            errors.append(f"Invalid CPU limit format: {cpu_limit}")

    # Memory validation
    memory_request = data.get("memory_request")
    if memory_request:
        if not is_valid_memory(memory_request):
            errors.append(f"Invalid memory request format: {memory_request}")

    memory_limit = data.get("memory_limit")
    if memory_limit:
        if not is_valid_memory(memory_limit):
            errors.append(f"Invalid memory limit format: {memory_limit}")

    # Replicas validation
    replicas = data.get("replicas")
    if replicas is not None:
        try:
            r = int(replicas)
            if r < 1:
                errors.append("Replicas must be at least 1")
        except (ValueError, TypeError):
            errors.append(f"Invalid replicas value: {replicas}")

    # Type validation
    pod_type = data.get("type")
    if pod_type and pod_type not in ("deployment", "daemonset", "statefulset"):
        errors.append(f"Invalid pod type: {pod_type}")

    return errors


def validate_node_data(data: dict) -> list[str]:
    """Validate node input data.

    Returns list of error messages (empty if valid).
    """
    errors = []

    # Required fields
    if not data.get("name"):
        errors.append("Node name is required")

    # CPU validation
    cpu_total = data.get("cpu_total")
    if cpu_total:
        if not is_valid_cpu(cpu_total):
            errors.append(f"Invalid CPU format: {cpu_total}")

    # Memory validation
    memory_total = data.get("memory_total")
    if memory_total:
        if not is_valid_memory(memory_total):
            errors.append(f"Invalid memory format: {memory_total}")

    # Max pods validation
    max_pods = data.get("max_pods")
    if max_pods is not None:
        try:
            m = int(max_pods)
            if m < 1:
                errors.append("max_pods must be at least 1")
        except (ValueError, TypeError):
            errors.append(f"Invalid max_pods value: {max_pods}")

    # Cloud provider validation
    provider = data.get("cloud_provider")
    if provider and provider not in ("gcp", "aws", "azure", "custom"):
        errors.append(f"Invalid cloud provider: {provider}")

    return errors


def is_valid_cpu(value: str) -> bool:
    """Check if CPU value is valid.

    Valid formats: "100m", "0.5", "2", "2000m"
    """
    if value is None:
        return False

    value = str(value).strip().lower()

    # Millicores format (e.g., "100m", "2000m")
    if value.endswith("m"):
        try:
            float(value[:-1])
            return True
        except ValueError:
            return False

    # Cores format (e.g., "0.5", "2")
    try:
        float(value)
        return True
    except ValueError:
        return False


def is_valid_memory(value: str) -> bool:
    """Check if memory value is valid.

    Valid formats: "128Mi", "1Gi", "512Ki", "1000000" (bytes)
    """
    if value is None:
        return False

    value = str(value).strip()

    # With unit suffix
    pattern = r"^\d+(\.\d+)?(Ki|Mi|Gi|Ti|K|M|G|T)$"
    if re.match(pattern, value):
        return True

    # Bytes (raw number)
    try:
        int(value)
        return True
    except ValueError:
        return False
