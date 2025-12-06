"""Pod model representing a Kubernetes pod."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class PodType(Enum):
    """Type of Kubernetes workload."""

    DEPLOYMENT = "deployment"
    DAEMONSET = "daemonset"
    STATEFULSET = "statefulset"


@dataclass
class Pod:
    """Represents a Kubernetes pod with resource requests and constraints."""

    name: str
    cpu_request: float  # In millicores (e.g., 500 = 500m = 0.5 cores)
    memory_request: int  # In MiB

    # Optional fields
    namespace: str = "default"
    cpu_limit: Optional[float] = None
    memory_limit: Optional[int] = None
    replicas: int = 1
    pod_type: PodType = PodType.DEPLOYMENT

    # Scheduling constraints
    labels: dict = field(default_factory=dict)
    node_selector: dict = field(default_factory=dict)
    tolerations: list = field(default_factory=list)
    affinity: dict = field(default_factory=dict)
    topology_spread_constraints: list = field(default_factory=list)

    # Tracking
    scheduled_node: Optional[str] = None

    def __post_init__(self):
        """Validate and set defaults."""
        if self.cpu_limit is None:
            self.cpu_limit = self.cpu_request
        if self.memory_limit is None:
            self.memory_limit = self.memory_request

    @property
    def is_daemonset(self) -> bool:
        """Check if this pod is a DaemonSet."""
        return self.pod_type == PodType.DAEMONSET

    @classmethod
    def from_dict(cls, data: dict) -> "Pod":
        """Create a Pod from a dictionary."""
        # Convert string CPU values (e.g., "500m", "2") to millicores
        cpu_request = parse_cpu(data.get("cpu_request", "100m"))
        cpu_limit = parse_cpu(data.get("cpu_limit")) if data.get("cpu_limit") else None

        # Convert string memory values (e.g., "128Mi", "1Gi") to MiB
        memory_request = parse_memory(data.get("memory_request", "128Mi"))
        memory_limit = parse_memory(data.get("memory_limit")) if data.get("memory_limit") else None

        pod_type = PodType(data.get("type", "deployment"))

        return cls(
            name=data["name"],
            cpu_request=cpu_request,
            memory_request=memory_request,
            namespace=data.get("namespace", "default"),
            cpu_limit=cpu_limit,
            memory_limit=memory_limit,
            replicas=data.get("replicas", 1),
            pod_type=pod_type,
            labels=data.get("labels", {}),
            node_selector=data.get("node_selector", {}),
            tolerations=data.get("tolerations", []),
            affinity=data.get("affinity", {}),
            topology_spread_constraints=data.get("topology_spread_constraints", []),
        )

    def to_dict(self) -> dict:
        """Convert Pod to dictionary."""
        return {
            "name": self.name,
            "namespace": self.namespace,
            "cpu_request": format_cpu(self.cpu_request),
            "cpu_limit": format_cpu(self.cpu_limit) if self.cpu_limit else None,
            "memory_request": format_memory(self.memory_request),
            "memory_limit": format_memory(self.memory_limit) if self.memory_limit else None,
            "replicas": self.replicas,
            "type": self.pod_type.value,
            "labels": self.labels,
            "node_selector": self.node_selector,
            "tolerations": self.tolerations,
            "affinity": self.affinity,
            "topology_spread_constraints": self.topology_spread_constraints,
            "scheduled_node": self.scheduled_node,
        }


def parse_cpu(value: str) -> float:
    """Parse CPU string to millicores.

    Examples:
        "100m" -> 100
        "0.5" -> 500
        "2" -> 2000
    """
    if value is None:
        return 0

    value = str(value).strip().lower()

    if value.endswith("m"):
        return float(value[:-1])
    else:
        return float(value) * 1000


def format_cpu(millicores: float) -> str:
    """Format millicores to string.

    Examples:
        100 -> "100m"
        2000 -> "2"
    """
    if millicores >= 1000 and millicores % 1000 == 0:
        return str(int(millicores / 1000))
    return f"{int(millicores)}m"


def parse_memory(value: str) -> int:
    """Parse memory string to MiB.

    Examples:
        "128Mi" -> 128
        "1Gi" -> 1024
        "512000Ki" -> 500
    """
    if value is None:
        return 0

    value = str(value).strip()

    units = {
        "Ki": 1 / 1024,
        "Mi": 1,
        "Gi": 1024,
        "Ti": 1024 * 1024,
        "K": 1 / 1024,
        "M": 1,
        "G": 1024,
        "T": 1024 * 1024,
    }

    for unit, multiplier in units.items():
        if value.endswith(unit):
            return int(float(value[:-len(unit)]) * multiplier)

    # Assume bytes if no unit
    return int(float(value) / (1024 * 1024))


def format_memory(mib: int) -> str:
    """Format MiB to string.

    Examples:
        128 -> "128Mi"
        1024 -> "1Gi"
    """
    if mib >= 1024 and mib % 1024 == 0:
        return f"{mib // 1024}Gi"
    return f"{mib}Mi"
