"""Cluster model representing a Kubernetes cluster."""

from dataclasses import dataclass, field
from typing import Optional

from .node import Node
from .pod import Pod, PodType


@dataclass
class Cluster:
    """Represents a Kubernetes cluster with nodes and pods."""

    name: str = "default-cluster"
    nodes: list[Node] = field(default_factory=list)
    pods: list[Pod] = field(default_factory=list)

    @property
    def total_nodes(self) -> int:
        """Total number of nodes."""
        return len(self.nodes)

    @property
    def total_pods(self) -> int:
        """Total number of pod instances (considering replicas)."""
        count = 0
        for pod in self.pods:
            if pod.is_daemonset:
                count += self.total_nodes
            else:
                count += pod.replicas
        return count

    @property
    def scheduled_pods(self) -> int:
        """Number of pods that have been scheduled."""
        return sum(node.pod_count for node in self.nodes)

    @property
    def unscheduled_pods(self) -> int:
        """Number of pods that could not be scheduled."""
        return self.total_pods - self.scheduled_pods

    @property
    def total_cpu_capacity(self) -> float:
        """Total CPU capacity across all nodes (millicores)."""
        return sum(node.cpu_total for node in self.nodes)

    @property
    def total_allocatable_cpu(self) -> float:
        """Total allocatable CPU across all nodes (millicores)."""
        return sum(node.allocatable_cpu for node in self.nodes)

    @property
    def total_used_cpu(self) -> float:
        """Total used CPU across all nodes (millicores)."""
        return sum(node.used_cpu for node in self.nodes)

    @property
    def total_memory_capacity(self) -> int:
        """Total memory capacity across all nodes (MiB)."""
        return sum(node.memory_total for node in self.nodes)

    @property
    def total_allocatable_memory(self) -> int:
        """Total allocatable memory across all nodes (MiB)."""
        return sum(node.allocatable_memory for node in self.nodes)

    @property
    def total_used_memory(self) -> int:
        """Total used memory across all nodes (MiB)."""
        return sum(node.used_memory for node in self.nodes)

    @property
    def cluster_cpu_utilization(self) -> float:
        """Cluster-wide CPU utilization percentage."""
        if self.total_allocatable_cpu == 0:
            return 0
        return (self.total_used_cpu / self.total_allocatable_cpu) * 100

    @property
    def cluster_memory_utilization(self) -> float:
        """Cluster-wide memory utilization percentage."""
        if self.total_allocatable_memory == 0:
            return 0
        return (self.total_used_memory / self.total_allocatable_memory) * 100

    def add_node(self, node: Node) -> None:
        """Add a node to the cluster."""
        self.nodes.append(node)

    def add_pod(self, pod: Pod) -> None:
        """Add a pod definition to the cluster."""
        self.pods.append(pod)

    def get_node(self, name: str) -> Optional[Node]:
        """Get a node by name."""
        for node in self.nodes:
            if node.name == name:
                return node
        return None

    def get_daemonsets(self) -> list[Pod]:
        """Get all DaemonSet pods."""
        return [pod for pod in self.pods if pod.is_daemonset]

    def get_regular_pods(self) -> list[Pod]:
        """Get all non-DaemonSet pods."""
        return [pod for pod in self.pods if not pod.is_daemonset]

    def clear_scheduling(self) -> None:
        """Clear all scheduling decisions."""
        for node in self.nodes:
            node.scheduled_pods = []
        for pod in self.pods:
            pod.scheduled_node = None

    def get_summary(self) -> dict:
        """Get cluster summary statistics."""
        return {
            "name": self.name,
            "nodes": self.total_nodes,
            "total_pods": self.total_pods,
            "scheduled_pods": self.scheduled_pods,
            "unscheduled_pods": self.unscheduled_pods,
            "cpu": {
                "capacity": self.total_cpu_capacity,
                "allocatable": self.total_allocatable_cpu,
                "used": self.total_used_cpu,
                "utilization": self.cluster_cpu_utilization,
            },
            "memory": {
                "capacity": self.total_memory_capacity,
                "allocatable": self.total_allocatable_memory,
                "used": self.total_used_memory,
                "utilization": self.cluster_memory_utilization,
            },
        }
