"""Scheduling constraint checkers for Kubernetes-like scheduling."""

from typing import Optional

from ..models.pod import Pod
from ..models.node import Node


class ConstraintChecker:
    """Checks scheduling constraints between pods and nodes."""

    @staticmethod
    def check_all(pod: Pod, node: Node) -> tuple[bool, Optional[str]]:
        """Check all constraints.

        Returns:
            Tuple of (can_schedule, reason_if_not)
        """
        checks = [
            ConstraintChecker.check_resources,
            ConstraintChecker.check_pod_limit,
            ConstraintChecker.check_taints_tolerations,
            ConstraintChecker.check_node_selector,
            ConstraintChecker.check_node_affinity,
        ]

        for check in checks:
            can_schedule, reason = check(pod, node)
            if not can_schedule:
                return False, reason

        return True, None

    @staticmethod
    def check_resources(pod: Pod, node: Node) -> tuple[bool, Optional[str]]:
        """Check if node has enough resources."""
        if node.available_cpu < pod.cpu_request:
            return False, f"Insufficient CPU: need {pod.cpu_request}m, have {node.available_cpu}m"

        if node.available_memory < pod.memory_request:
            return False, f"Insufficient memory: need {pod.memory_request}Mi, have {node.available_memory}Mi"

        return True, None

    @staticmethod
    def check_pod_limit(pod: Pod, node: Node) -> tuple[bool, Optional[str]]:
        """Check if node has available pod slots."""
        if node.available_pod_slots <= 0:
            return False, f"Node at max pods ({node.max_pods})"

        return True, None

    @staticmethod
    def check_taints_tolerations(pod: Pod, node: Node) -> tuple[bool, Optional[str]]:
        """Check if pod tolerates all node taints.

        Taint format: {"key": "...", "value": "...", "effect": "NoSchedule|PreferNoSchedule|NoExecute"}
        Toleration format: {"key": "...", "operator": "Equal|Exists", "value": "...", "effect": "..."}
        """
        for taint in node.taints:
            if not ConstraintChecker._tolerates_taint(pod.tolerations, taint):
                effect = taint.get("effect", "NoSchedule")
                if effect in ("NoSchedule", "NoExecute"):
                    return False, f"Pod does not tolerate taint: {taint.get('key')}={taint.get('value')}:{effect}"

        return True, None

    @staticmethod
    def _tolerates_taint(tolerations: list, taint: dict) -> bool:
        """Check if any toleration matches the taint."""
        taint_key = taint.get("key", "")
        taint_value = taint.get("value", "")
        taint_effect = taint.get("effect", "")

        for toleration in tolerations:
            tol_key = toleration.get("key", "")
            tol_operator = toleration.get("operator", "Equal")
            tol_value = toleration.get("value", "")
            tol_effect = toleration.get("effect", "")

            # Empty key with Exists operator matches all taints
            if tol_key == "" and tol_operator == "Exists":
                if tol_effect == "" or tol_effect == taint_effect:
                    return True
                continue

            # Key must match
            if tol_key != taint_key:
                continue

            # Effect must match (empty toleration effect matches all)
            if tol_effect != "" and tol_effect != taint_effect:
                continue

            # Check operator
            if tol_operator == "Exists":
                return True
            elif tol_operator == "Equal":
                if tol_value == taint_value:
                    return True

        return False

    @staticmethod
    def check_node_selector(pod: Pod, node: Node) -> tuple[bool, Optional[str]]:
        """Check if node matches pod's node selector."""
        for key, value in pod.node_selector.items():
            if node.labels.get(key) != value:
                return False, f"Node selector mismatch: {key}={value}"

        return True, None

    @staticmethod
    def check_node_affinity(pod: Pod, node: Node) -> tuple[bool, Optional[str]]:
        """Check node affinity rules.

        Supports requiredDuringSchedulingIgnoredDuringExecution.
        Preferred affinity is not a hard constraint.
        """
        affinity = pod.affinity.get("nodeAffinity", {})
        required = affinity.get("requiredDuringSchedulingIgnoredDuringExecution", {})

        if not required:
            return True, None

        node_selector_terms = required.get("nodeSelectorTerms", [])
        if not node_selector_terms:
            return True, None

        # At least one term must match
        for term in node_selector_terms:
            if ConstraintChecker._matches_node_selector_term(node, term):
                return True, None

        return False, "Node affinity requirements not met"

    @staticmethod
    def _matches_node_selector_term(node: Node, term: dict) -> bool:
        """Check if node matches a node selector term."""
        match_expressions = term.get("matchExpressions", [])
        match_fields = term.get("matchFields", [])

        # All expressions must match
        for expr in match_expressions:
            if not ConstraintChecker._matches_expression(node.labels, expr):
                return False

        # matchFields typically match node metadata (name, etc.)
        # Simplified implementation - treat as labels
        for expr in match_fields:
            if not ConstraintChecker._matches_expression(node.labels, expr):
                return False

        return True

    @staticmethod
    def _matches_expression(labels: dict, expression: dict) -> bool:
        """Check if labels match a single expression."""
        key = expression.get("key", "")
        operator = expression.get("operator", "In")
        values = expression.get("values", [])

        label_value = labels.get(key)

        if operator == "In":
            return label_value in values
        elif operator == "NotIn":
            return label_value not in values
        elif operator == "Exists":
            return key in labels
        elif operator == "DoesNotExist":
            return key not in labels
        elif operator == "Gt":
            try:
                return float(label_value) > float(values[0])
            except (ValueError, TypeError, IndexError):
                return False
        elif operator == "Lt":
            try:
                return float(label_value) < float(values[0])
            except (ValueError, TypeError, IndexError):
                return False

        return False
