"""Node model representing a Kubernetes node."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from .pod import parse_cpu, parse_memory, format_cpu, format_memory


class CloudProvider(Enum):
    """Supported cloud providers."""

    GCP = "gcp"
    AWS = "aws"
    AZURE = "azure"
    CUSTOM = "custom"


@dataclass
class SystemOverhead:
    """System resource overhead configuration."""

    kubelet_cpu: float = 100  # millicores
    kubelet_memory: int = 100  # MiB
    runtime_cpu: float = 100  # millicores
    runtime_memory: int = 100  # MiB
    os_reserved_cpu: float = 100  # millicores
    os_reserved_memory: int = 500  # MiB
    eviction_threshold_memory: int = 100  # MiB

    @property
    def total_cpu(self) -> float:
        """Total CPU overhead in millicores."""
        return self.kubelet_cpu + self.runtime_cpu + self.os_reserved_cpu

    @property
    def total_memory(self) -> int:
        """Total memory overhead in MiB."""
        return (
            self.kubelet_memory
            + self.runtime_memory
            + self.os_reserved_memory
            + self.eviction_threshold_memory
        )


@dataclass
class Node:
    """Represents a Kubernetes node with capacity and constraints."""

    name: str
    cpu_total: float  # In millicores
    memory_total: int  # In MiB

    # Limits
    max_pods: int = 110
    max_ips: int = 110

    # Cloud provider info
    cloud_provider: CloudProvider = CloudProvider.CUSTOM
    instance_type: Optional[str] = None

    # Scheduling constraints
    labels: dict = field(default_factory=dict)
    taints: list = field(default_factory=list)

    # System overhead
    overhead: SystemOverhead = field(default_factory=SystemOverhead)

    # Tracking scheduled pods
    scheduled_pods: list = field(default_factory=list)

    @property
    def allocatable_cpu(self) -> float:
        """CPU available for pods after system overhead."""
        return max(0, self.cpu_total - self.overhead.total_cpu)

    @property
    def allocatable_memory(self) -> int:
        """Memory available for pods after system overhead."""
        return max(0, self.memory_total - self.overhead.total_memory)

    @property
    def used_cpu(self) -> float:
        """Total CPU requested by scheduled pods."""
        return sum(pod.cpu_request for pod in self.scheduled_pods)

    @property
    def used_memory(self) -> int:
        """Total memory requested by scheduled pods."""
        return sum(pod.memory_request for pod in self.scheduled_pods)

    @property
    def available_cpu(self) -> float:
        """Remaining allocatable CPU."""
        return max(0, self.allocatable_cpu - self.used_cpu)

    @property
    def available_memory(self) -> int:
        """Remaining allocatable memory."""
        return max(0, self.allocatable_memory - self.used_memory)

    @property
    def pod_count(self) -> int:
        """Number of scheduled pods."""
        return len(self.scheduled_pods)

    @property
    def available_pod_slots(self) -> int:
        """Remaining pod slots."""
        return max(0, self.max_pods - self.pod_count)

    @property
    def cpu_utilization(self) -> float:
        """CPU utilization as percentage of allocatable."""
        if self.allocatable_cpu == 0:
            return 0
        return (self.used_cpu / self.allocatable_cpu) * 100

    @property
    def memory_utilization(self) -> float:
        """Memory utilization as percentage of allocatable."""
        if self.allocatable_memory == 0:
            return 0
        return (self.used_memory / self.allocatable_memory) * 100

    def can_fit(self, cpu: float, memory: int) -> bool:
        """Check if node can fit the given resources."""
        return (
            self.available_cpu >= cpu
            and self.available_memory >= memory
            and self.available_pod_slots > 0
        )

    def schedule_pod(self, pod) -> bool:
        """Attempt to schedule a pod on this node.

        Returns True if successful, False otherwise.
        """
        if not self.can_fit(pod.cpu_request, pod.memory_request):
            return False

        self.scheduled_pods.append(pod)
        pod.scheduled_node = self.name
        return True

    @classmethod
    def from_dict(cls, data: dict) -> "Node":
        """Create a Node from a dictionary."""
        cpu_total = parse_cpu(data.get("cpu_total", "4"))
        memory_total = parse_memory(data.get("memory_total", "16Gi"))

        provider = CloudProvider(data.get("cloud_provider", "custom"))

        overhead_data = data.get("overhead", {})
        overhead = SystemOverhead(
            kubelet_cpu=overhead_data.get("kubelet_cpu", 100),
            kubelet_memory=overhead_data.get("kubelet_memory", 100),
            runtime_cpu=overhead_data.get("runtime_cpu", 100),
            runtime_memory=overhead_data.get("runtime_memory", 100),
            os_reserved_cpu=overhead_data.get("os_reserved_cpu", 100),
            os_reserved_memory=overhead_data.get("os_reserved_memory", 500),
            eviction_threshold_memory=overhead_data.get("eviction_threshold_memory", 100),
        )

        return cls(
            name=data["name"],
            cpu_total=cpu_total,
            memory_total=memory_total,
            max_pods=data.get("max_pods", 110),
            max_ips=data.get("max_ips", 110),
            cloud_provider=provider,
            instance_type=data.get("instance_type"),
            labels=data.get("labels", {}),
            taints=data.get("taints", []),
            overhead=overhead,
        )

    def to_dict(self) -> dict:
        """Convert Node to dictionary."""
        return {
            "name": self.name,
            "cpu_total": format_cpu(self.cpu_total),
            "memory_total": format_memory(self.memory_total),
            "max_pods": self.max_pods,
            "max_ips": self.max_ips,
            "cloud_provider": self.cloud_provider.value,
            "instance_type": self.instance_type,
            "labels": self.labels,
            "taints": self.taints,
            "overhead": {
                "kubelet_cpu": self.overhead.kubelet_cpu,
                "kubelet_memory": self.overhead.kubelet_memory,
                "runtime_cpu": self.overhead.runtime_cpu,
                "runtime_memory": self.overhead.runtime_memory,
                "os_reserved_cpu": self.overhead.os_reserved_cpu,
                "os_reserved_memory": self.overhead.os_reserved_memory,
                "eviction_threshold_memory": self.overhead.eviction_threshold_memory,
            },
            "allocatable_cpu": format_cpu(self.allocatable_cpu),
            "allocatable_memory": format_memory(self.allocatable_memory),
            "used_cpu": format_cpu(self.used_cpu),
            "used_memory": format_memory(self.used_memory),
            "pod_count": self.pod_count,
        }
