"""Reusable visualization components."""

import plotly.graph_objects as go

from ..models.cluster import Cluster
from ..models.node import Node
from ..models.pod import format_cpu, format_memory
from .colors import COLORS


def create_cluster_summary_card(cluster: Cluster) -> go.Figure:
    """Create a summary card for cluster stats.

    Args:
        cluster: Cluster to summarize

    Returns:
        Plotly Figure
    """
    summary = cluster.get_summary()

    # Create text for each metric
    lines = [
        f"<b>Nodes:</b> {summary['nodes']}",
        f"<b>Pods:</b> {summary['scheduled_pods']}/{summary['total_pods']}",
        "",
        f"<b>CPU:</b> {format_cpu(summary['cpu']['used'])}/{format_cpu(summary['cpu']['allocatable'])} ({summary['cpu']['utilization']:.1f}%)",
        f"<b>Memory:</b> {format_memory(summary['memory']['used'])}/{format_memory(summary['memory']['allocatable'])} ({summary['memory']['utilization']:.1f}%)",
    ]

    if summary['unscheduled_pods'] > 0:
        lines.append("")
        lines.append(f"<span style='color:{COLORS['warning']}'><b>Unscheduled:</b> {summary['unscheduled_pods']} pods</span>")

    fig = go.Figure()

    fig.add_annotation(
        x=0.5,
        y=0.5,
        text="<br>".join(lines),
        showarrow=False,
        font=dict(color=COLORS["text_primary"], size=14),
        xref="paper",
        yref="paper",
        align="left",
    )

    fig.update_layout(
        plot_bgcolor=COLORS["node_background"],
        paper_bgcolor=COLORS["node_background"],
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(l=20, r=20, t=20, b=20),
        height=200,
    )

    return fig


def create_utilization_gauge(
    value: float,
    title: str,
    max_value: float = 100
) -> go.Figure:
    """Create a gauge chart for utilization.

    Args:
        value: Current value
        title: Gauge title
        max_value: Maximum value (default 100 for percentage)

    Returns:
        Plotly Figure
    """
    # Determine color based on percentage
    percentage = (value / max_value) * 100 if max_value > 0 else 0

    if percentage < 50:
        bar_color = COLORS["success"]
    elif percentage < 80:
        bar_color = COLORS["warning"]
    else:
        bar_color = COLORS["unschedulable"]

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": title, "font": {"color": COLORS["text_primary"]}},
        number={"suffix": "%", "font": {"color": COLORS["text_primary"]}},
        gauge={
            "axis": {"range": [0, max_value], "tickcolor": COLORS["text_secondary"]},
            "bar": {"color": bar_color},
            "bgcolor": COLORS["available"],
            "bordercolor": COLORS["node_border"],
        },
    ))

    fig.update_layout(
        plot_bgcolor=COLORS["node_background"],
        paper_bgcolor=COLORS["node_background"],
        height=200,
        margin=dict(l=20, r=20, t=50, b=20),
    )

    return fig


def create_pod_distribution_chart(cluster: Cluster) -> go.Figure:
    """Create a bar chart showing pod distribution across nodes.

    Args:
        cluster: Cluster to analyze

    Returns:
        Plotly Figure
    """
    node_names = [node.name for node in cluster.nodes]
    pod_counts = [node.pod_count for node in cluster.nodes]
    max_pods = [node.max_pods for node in cluster.nodes]

    fig = go.Figure()

    # Current pods
    fig.add_trace(go.Bar(
        x=node_names,
        y=pod_counts,
        name="Scheduled Pods",
        marker_color=COLORS["success"],
    ))

    # Max pods line
    fig.add_trace(go.Scatter(
        x=node_names,
        y=max_pods,
        name="Max Pods",
        mode="lines+markers",
        marker_color=COLORS["warning"],
        line=dict(dash="dash"),
    ))

    fig.update_layout(
        title="Pod Distribution",
        title_font_color=COLORS["text_primary"],
        plot_bgcolor=COLORS["node_background"],
        paper_bgcolor=COLORS["node_background"],
        xaxis=dict(
            title="Node",
            title_font_color=COLORS["text_primary"],
            tickfont_color=COLORS["text_secondary"],
        ),
        yaxis=dict(
            title="Pods",
            title_font_color=COLORS["text_primary"],
            tickfont_color=COLORS["text_secondary"],
        ),
        legend=dict(font_color=COLORS["text_primary"]),
        height=300,
        margin=dict(l=50, r=20, t=50, b=50),
    )

    return fig


def create_resource_comparison_chart(cluster: Cluster) -> go.Figure:
    """Create a grouped bar chart comparing CPU and memory usage.

    Args:
        cluster: Cluster to analyze

    Returns:
        Plotly Figure
    """
    node_names = [node.name for node in cluster.nodes]
    cpu_util = [node.cpu_utilization for node in cluster.nodes]
    mem_util = [node.memory_utilization for node in cluster.nodes]

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=node_names,
        y=cpu_util,
        name="CPU %",
        marker_color="#3498db",
    ))

    fig.add_trace(go.Bar(
        x=node_names,
        y=mem_util,
        name="Memory %",
        marker_color="#9b59b6",
    ))

    fig.update_layout(
        title="Resource Utilization by Node",
        title_font_color=COLORS["text_primary"],
        plot_bgcolor=COLORS["node_background"],
        paper_bgcolor=COLORS["node_background"],
        barmode="group",
        xaxis=dict(
            title="Node",
            title_font_color=COLORS["text_primary"],
            tickfont_color=COLORS["text_secondary"],
        ),
        yaxis=dict(
            title="Utilization %",
            title_font_color=COLORS["text_primary"],
            tickfont_color=COLORS["text_secondary"],
            range=[0, 100],
        ),
        legend=dict(font_color=COLORS["text_primary"]),
        height=300,
        margin=dict(l=50, r=20, t=50, b=50),
    )

    return fig
