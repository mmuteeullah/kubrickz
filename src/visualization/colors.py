"""Color schemes for visualization."""

from typing import Optional

# Namespace color palette (20 distinct colors)
NAMESPACE_COLORS = [
    "#3498db",  # Blue
    "#e74c3c",  # Red
    "#2ecc71",  # Green
    "#9b59b6",  # Purple
    "#f39c12",  # Orange
    "#1abc9c",  # Teal
    "#e91e63",  # Pink
    "#00bcd4",  # Cyan
    "#8bc34a",  # Light Green
    "#ff5722",  # Deep Orange
    "#673ab7",  # Deep Purple
    "#009688",  # Teal variant
    "#ffc107",  # Amber
    "#795548",  # Brown
    "#607d8b",  # Blue Grey
    "#4caf50",  # Green variant
    "#ff9800",  # Orange variant
    "#03a9f4",  # Light Blue
    "#cddc39",  # Lime
    "#9c27b0",  # Purple variant
]

# Special colors
COLORS = {
    "system_reserved": "#4a4a4a",
    "available": "#1a1a2e",
    "daemonset": "#ff6b6b",
    "unschedulable": "#ff4444",
    "warning": "#ffa500",
    "success": "#2ecc71",
    "node_border": "#ffffff",
    "node_background": "#0e1117",
    "text_primary": "#ffffff",
    "text_secondary": "#888888",
}

# Category colors for pod types
CATEGORY_COLORS = {
    "system": "#4a4a4a",
    "logging": "#9b59b6",
    "monitoring": "#3498db",
    "networking": "#1abc9c",
    "storage": "#e67e22",
    "gcp": "#4285f4",
    "aws": "#ff9900",
    "azure": "#0078d4",
}


class ColorManager:
    """Manages color assignments for namespaces and pods."""

    def __init__(self):
        """Initialize color manager."""
        self._namespace_map: dict[str, str] = {}
        self._next_color_index = 0

    def get_namespace_color(self, namespace: str) -> str:
        """Get color for a namespace.

        Same namespace always gets the same color.
        """
        if namespace not in self._namespace_map:
            color = NAMESPACE_COLORS[self._next_color_index % len(NAMESPACE_COLORS)]
            self._namespace_map[namespace] = color
            self._next_color_index += 1

        return self._namespace_map[namespace]

    def get_pod_color(
        self,
        namespace: str,
        is_daemonset: bool = False,
        category: Optional[str] = None
    ) -> str:
        """Get color for a pod.

        Args:
            namespace: Pod namespace
            is_daemonset: Whether pod is a DaemonSet
            category: Optional category override

        Returns:
            Hex color string
        """
        if is_daemonset and category:
            return CATEGORY_COLORS.get(category, COLORS["daemonset"])

        if is_daemonset:
            return COLORS["daemonset"]

        return self.get_namespace_color(namespace)

    def reset(self):
        """Reset color assignments."""
        self._namespace_map = {}
        self._next_color_index = 0


def darken_color(hex_color: str, factor: float = 0.7) -> str:
    """Darken a hex color by a factor.

    Args:
        hex_color: Color in #RRGGBB format
        factor: Darkening factor (0-1, lower is darker)

    Returns:
        Darkened color in #RRGGBB format
    """
    hex_color = hex_color.lstrip("#")
    r = int(int(hex_color[0:2], 16) * factor)
    g = int(int(hex_color[2:4], 16) * factor)
    b = int(int(hex_color[4:6], 16) * factor)
    return f"#{r:02x}{g:02x}{b:02x}"


def lighten_color(hex_color: str, factor: float = 1.3) -> str:
    """Lighten a hex color by a factor.

    Args:
        hex_color: Color in #RRGGBB format
        factor: Lightening factor (>1)

    Returns:
        Lightened color in #RRGGBB format
    """
    hex_color = hex_color.lstrip("#")
    r = min(255, int(int(hex_color[0:2], 16) * factor))
    g = min(255, int(int(hex_color[2:4], 16) * factor))
    b = min(255, int(int(hex_color[4:6], 16) * factor))
    return f"#{r:02x}{g:02x}{b:02x}"
