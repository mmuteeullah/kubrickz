"""Scheduler for bin-packing pods onto nodes."""

from dataclasses import dataclass, field
from typing import Optional
import copy

from ..models.pod import Pod, PodType
from ..models.node import Node
from ..models.cluster import Cluster
from .constraints import ConstraintChecker


@dataclass
class SchedulingResult:
    """Result of scheduling attempt."""

    success: bool
    node_name: Optional[str] = None
    reason: Optional[str] = None


@dataclass
class ClusterSchedulingResult:
    """Result of scheduling all pods in a cluster."""

    scheduled: list = field(default_factory=list)  # List of (pod, node_name)
    unscheduled: list = field(default_factory=list)  # List of (pod, reason)


class Scheduler:
    """Schedules pods onto nodes using First Fit Decreasing algorithm."""

    def __init__(self, cluster: Cluster):
        """Initialize scheduler with a cluster."""
        self.cluster = cluster

    def schedule_all(self) -> ClusterSchedulingResult:
        """Schedule all pods in the cluster.

        Uses First Fit Decreasing (FFD) algorithm:
        1. Schedule DaemonSets first (one per node)
        2. Sort regular pods by resource request (descending)
        3. For each pod, try to fit in first available node
        """
        self.cluster.clear_scheduling()
        result = ClusterSchedulingResult()

        # Phase 1: Schedule DaemonSets
        self._schedule_daemonsets(result)

        # Phase 2: Schedule regular pods using FFD
        self._schedule_regular_pods(result)

        return result

    def _schedule_daemonsets(self, result: ClusterSchedulingResult) -> None:
        """Schedule DaemonSets to all matching nodes."""
        daemonsets = self.cluster.get_daemonsets()

        for ds_template in daemonsets:
            for node in self.cluster.nodes:
                # Create a copy of the pod for this node
                ds_pod = copy.copy(ds_template)
                ds_pod.name = f"{ds_template.name}-{node.name}"
                ds_pod.replicas = 1

                can_schedule, reason = ConstraintChecker.check_all(ds_pod, node)

                if can_schedule:
                    node.schedule_pod(ds_pod)
                    result.scheduled.append((ds_pod, node.name))
                else:
                    result.unscheduled.append((ds_pod, reason))

    def _schedule_regular_pods(self, result: ClusterSchedulingResult) -> None:
        """Schedule regular pods using First Fit Decreasing."""
        pods = self.cluster.get_regular_pods()

        # Expand replicas
        expanded_pods = []
        for pod in pods:
            for i in range(pod.replicas):
                pod_copy = copy.copy(pod)
                pod_copy.name = f"{pod.name}-{i}" if pod.replicas > 1 else pod.name
                pod_copy.replicas = 1
                expanded_pods.append(pod_copy)

        # Sort by resource request (descending) - larger pods first
        expanded_pods.sort(
            key=lambda p: (p.cpu_request + p.memory_request / 1024),
            reverse=True
        )

        for pod in expanded_pods:
            scheduled = self._try_schedule_pod(pod, result)
            if not scheduled:
                result.unscheduled.append((pod, "No node with sufficient resources"))

    def _try_schedule_pod(self, pod: Pod, result: ClusterSchedulingResult) -> bool:
        """Try to schedule a pod on any available node."""
        # Sort nodes by available resources (First Fit - find first that works)
        # Could be changed to Best Fit (smallest node that works) in Phase 2

        for node in self.cluster.nodes:
            can_schedule, reason = ConstraintChecker.check_all(pod, node)

            if can_schedule:
                node.schedule_pod(pod)
                result.scheduled.append((pod, node.name))
                return True

        return False

    def schedule_pod(self, pod: Pod) -> SchedulingResult:
        """Schedule a single pod.

        Returns SchedulingResult indicating success/failure.
        """
        for node in self.cluster.nodes:
            can_schedule, reason = ConstraintChecker.check_all(pod, node)

            if can_schedule:
                node.schedule_pod(pod)
                return SchedulingResult(
                    success=True,
                    node_name=node.name
                )

        return SchedulingResult(
            success=False,
            reason="No node with sufficient resources and matching constraints"
        )
