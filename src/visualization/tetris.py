"""Tetris-style visualization for pod placement."""

from dataclasses import dataclass
from typing import Optional

import plotly.graph_objects as go

from ..models.node import Node
from ..models.cluster import Cluster
from ..models.pod import Pod, format_cpu, format_memory
from .colors import ColorManager, COLORS, darken_color


@dataclass
class BlockDimensions:
    """Dimensions for a pod block in the visualization."""

    x: float
    y: float
    width: float
    height: float


class TetrisVisualizer:
    """Creates Tetris-style visualizations of pod placement."""

    def __init__(self):
        """Initialize visualizer."""
        self.color_manager = ColorManager()
        self.node_width = 300  # pixels
        self.node_height = 400  # pixels
        self.padding = 10
        self.header_height = 40

    def visualize_cluster(
        self,
        cluster: Cluster,
        show_by: str = "cpu"  # "cpu" or "memory"
    ) -> go.Figure:
        """Create visualization for entire cluster.

        Args:
            cluster: Cluster to visualize
            show_by: Size blocks by "cpu" or "memory"

        Returns:
            Plotly Figure
        """
        num_nodes = len(cluster.nodes)
        if num_nodes == 0:
            return self._empty_figure("No nodes to display")

        # Calculate figure dimensions
        total_width = num_nodes * (self.node_width + self.padding * 2)
        fig_height = self.node_height + 100  # Extra space for title/legend

        fig = go.Figure()

        for i, node in enumerate(cluster.nodes):
            x_offset = i * (self.node_width + self.padding * 2) + self.padding
            self._add_node_visualization(fig, node, x_offset, show_by)

        # Layout
        fig.update_layout(
            title=dict(
                text=f"Cluster: {cluster.name}",
                font=dict(color=COLORS["text_primary"], size=16),
            ),
            showlegend=False,
            plot_bgcolor=COLORS["node_background"],
            paper_bgcolor=COLORS["node_background"],
            width=max(800, total_width),
            height=fig_height,
            xaxis=dict(
                visible=False,
                range=[0, total_width],
            ),
            yaxis=dict(
                visible=False,
                range=[0, self.node_height],
                scaleanchor="x",
            ),
            margin=dict(l=20, r=20, t=50, b=20),
        )

        return fig

    def visualize_node(
        self,
        node: Node,
        show_by: str = "cpu"
    ) -> go.Figure:
        """Create visualization for a single node.

        Args:
            node: Node to visualize
            show_by: Size blocks by "cpu" or "memory"

        Returns:
            Plotly Figure
        """
        fig = go.Figure()

        self._add_node_visualization(fig, node, self.padding, show_by)

        fig.update_layout(
            title=dict(
                text=f"Node: {node.name}",
                font=dict(color=COLORS["text_primary"], size=16),
            ),
            showlegend=False,
            plot_bgcolor=COLORS["node_background"],
            paper_bgcolor=COLORS["node_background"],
            width=self.node_width + 100,
            height=self.node_height + 100,
            xaxis=dict(
                visible=False,
                range=[0, self.node_width + self.padding * 2],
            ),
            yaxis=dict(
                visible=False,
                range=[0, self.node_height],
            ),
            margin=dict(l=20, r=20, t=50, b=20),
        )

        return fig

    def _add_node_visualization(
        self,
        fig: go.Figure,
        node: Node,
        x_offset: float,
        show_by: str
    ) -> None:
        """Add a node's visualization to the figure."""
        inner_width = self.node_width - self.padding * 2
        inner_height = self.node_height - self.header_height - self.padding * 2

        # Node border
        fig.add_shape(
            type="rect",
            x0=x_offset,
            y0=0,
            x1=x_offset + self.node_width,
            y1=self.node_height,
            line=dict(color=COLORS["node_border"], width=2),
            fillcolor=COLORS["node_background"],
        )

        # Node header
        header_text = f"{node.name}"
        if node.instance_type:
            header_text += f" ({node.instance_type})"

        fig.add_annotation(
            x=x_offset + self.node_width / 2,
            y=self.node_height - self.header_height / 2,
            text=header_text,
            showarrow=False,
            font=dict(color=COLORS["text_primary"], size=12),
        )

        # System reserved area
        if show_by == "cpu":
            total_resource = node.allocatable_cpu + node.overhead.total_cpu
            overhead_fraction = node.overhead.total_cpu / total_resource if total_resource > 0 else 0
        else:
            total_resource = node.allocatable_memory + node.overhead.total_memory
            overhead_fraction = node.overhead.total_memory / total_resource if total_resource > 0 else 0

        overhead_height = inner_height * overhead_fraction

        fig.add_shape(
            type="rect",
            x0=x_offset + self.padding,
            y0=self.padding,
            x1=x_offset + self.node_width - self.padding,
            y1=self.padding + overhead_height,
            fillcolor=COLORS["system_reserved"],
            line=dict(color=darken_color(COLORS["system_reserved"]), width=1),
        )

        fig.add_annotation(
            x=x_offset + self.node_width / 2,
            y=self.padding + overhead_height / 2,
            text="System Reserved",
            showarrow=False,
            font=dict(color=COLORS["text_secondary"], size=9),
        )

        # Pod blocks
        current_y = self.padding + overhead_height
        available_height = inner_height - overhead_height

        if show_by == "cpu":
            allocatable = node.allocatable_cpu
        else:
            allocatable = node.allocatable_memory

        for pod in node.scheduled_pods:
            if show_by == "cpu":
                pod_fraction = pod.cpu_request / allocatable if allocatable > 0 else 0
            else:
                pod_fraction = pod.memory_request / allocatable if allocatable > 0 else 0

            pod_height = available_height * pod_fraction
            pod_color = self.color_manager.get_pod_color(
                pod.namespace,
                is_daemonset=pod.is_daemonset
            )

            # Pod block
            fig.add_shape(
                type="rect",
                x0=x_offset + self.padding,
                y0=current_y,
                x1=x_offset + self.node_width - self.padding,
                y1=current_y + pod_height,
                fillcolor=pod_color,
                line=dict(color=darken_color(pod_color), width=1),
            )

            # Pod label (if block is large enough)
            if pod_height > 20:
                cpu_str = format_cpu(pod.cpu_request)
                mem_str = format_memory(pod.memory_request)
                label = f"{pod.name}<br>{cpu_str} / {mem_str}"

                fig.add_annotation(
                    x=x_offset + self.node_width / 2,
                    y=current_y + pod_height / 2,
                    text=label,
                    showarrow=False,
                    font=dict(color=COLORS["text_primary"], size=9),
                    align="center",
                )

            current_y += pod_height

        # Resource bars at bottom
        self._add_resource_bars(fig, node, x_offset)

    def _add_resource_bars(self, fig: go.Figure, node: Node, x_offset: float) -> None:
        """Add CPU and memory utilization bars below node."""
        bar_y = -20
        bar_height = 8
        bar_width = self.node_width - self.padding * 2

        # CPU bar
        cpu_util = node.cpu_utilization / 100
        fig.add_shape(
            type="rect",
            x0=x_offset + self.padding,
            y0=bar_y,
            x1=x_offset + self.node_width - self.padding,
            y1=bar_y + bar_height,
            fillcolor=COLORS["available"],
            line=dict(color=COLORS["node_border"], width=1),
        )
        fig.add_shape(
            type="rect",
            x0=x_offset + self.padding,
            y0=bar_y,
            x1=x_offset + self.padding + bar_width * cpu_util,
            y1=bar_y + bar_height,
            fillcolor=self._utilization_color(cpu_util),
            line=dict(width=0),
        )
        fig.add_annotation(
            x=x_offset + self.node_width / 2,
            y=bar_y + bar_height + 5,
            text=f"CPU: {node.cpu_utilization:.0f}%",
            showarrow=False,
            font=dict(color=COLORS["text_secondary"], size=9),
        )

        # Memory bar
        bar_y -= 25
        mem_util = node.memory_utilization / 100
        fig.add_shape(
            type="rect",
            x0=x_offset + self.padding,
            y0=bar_y,
            x1=x_offset + self.node_width - self.padding,
            y1=bar_y + bar_height,
            fillcolor=COLORS["available"],
            line=dict(color=COLORS["node_border"], width=1),
        )
        fig.add_shape(
            type="rect",
            x0=x_offset + self.padding,
            y0=bar_y,
            x1=x_offset + self.padding + bar_width * mem_util,
            y1=bar_y + bar_height,
            fillcolor=self._utilization_color(mem_util),
            line=dict(width=0),
        )
        fig.add_annotation(
            x=x_offset + self.node_width / 2,
            y=bar_y + bar_height + 5,
            text=f"Mem: {node.memory_utilization:.0f}%",
            showarrow=False,
            font=dict(color=COLORS["text_secondary"], size=9),
        )

        # Pod count
        fig.add_annotation(
            x=x_offset + self.node_width / 2,
            y=bar_y - 15,
            text=f"Pods: {node.pod_count}/{node.max_pods}",
            showarrow=False,
            font=dict(color=COLORS["text_secondary"], size=9),
        )

    def _utilization_color(self, utilization: float) -> str:
        """Get color based on utilization level."""
        if utilization < 0.5:
            return COLORS["success"]
        elif utilization < 0.8:
            return COLORS["warning"]
        else:
            return COLORS["unschedulable"]

    def _empty_figure(self, message: str) -> go.Figure:
        """Create an empty figure with a message."""
        fig = go.Figure()
        fig.add_annotation(
            x=0.5,
            y=0.5,
            text=message,
            showarrow=False,
            font=dict(color=COLORS["text_secondary"], size=16),
            xref="paper",
            yref="paper",
        )
        fig.update_layout(
            plot_bgcolor=COLORS["node_background"],
            paper_bgcolor=COLORS["node_background"],
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
        )
        return fig
