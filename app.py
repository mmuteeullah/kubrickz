"""Kubrickz - Kubernetes Capacity Visualization Tool.

Fit your pods like Tetris blocks.
"""

import streamlit as st

from src.models.pod import Pod, PodType
from src.models.node import Node, CloudProvider, SystemOverhead
from src.models.cluster import Cluster
from src.scheduling.scheduler import Scheduler
from src.visualization.tetris import TetrisVisualizer
from src.visualization.components import (
    create_cluster_summary_card,
    create_pod_distribution_chart,
    create_resource_comparison_chart,
)
from src.parsers.csv_parser import parse_csv
from src.parsers.excel_parser import parse_excel
from src.data.templates import get_daemonset_templates, get_template_categories


def main():
    """Main application entry point."""
    st.set_page_config(
        page_title="Kubrickz",
        page_icon="🧱",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Initialize session state
    if "cluster" not in st.session_state:
        st.session_state.cluster = Cluster(name="my-cluster")
    if "scheduled" not in st.session_state:
        st.session_state.scheduled = False

    # Header
    st.title("🧱 Kubrickz")
    st.caption("Fit your pods like Tetris blocks")

    # Sidebar
    with st.sidebar:
        st.header("Configuration")

        # Tabs for input methods
        input_tab = st.radio(
            "Input Method",
            ["Manual", "File Upload", "Templates"],
            horizontal=True,
        )

        if input_tab == "Manual":
            render_manual_input()
        elif input_tab == "File Upload":
            render_file_upload()
        else:
            render_templates()

        st.divider()

        # System overhead configuration
        with st.expander("System Overhead Settings"):
            render_overhead_settings()

        st.divider()

        # Actions
        if st.button("🔄 Schedule Pods", use_container_width=True, type="primary"):
            schedule_pods()

        if st.button("🗑️ Clear All", use_container_width=True):
            clear_all()

    # Main content
    render_main_content()


def render_manual_input():
    """Render manual input forms for pods and nodes."""
    st.subheader("Add Node")

    with st.form("add_node"):
        node_name = st.text_input("Node Name", value=f"node-{len(st.session_state.cluster.nodes) + 1}")

        col1, col2 = st.columns(2)
        with col1:
            cpu_total = st.text_input("CPU (cores)", value="8")
        with col2:
            memory_total = st.text_input("Memory", value="32Gi")

        col3, col4 = st.columns(2)
        with col3:
            max_pods = st.number_input("Max Pods", value=110, min_value=1)
        with col4:
            cloud_provider = st.selectbox(
                "Cloud Provider",
                ["custom", "gcp", "aws", "azure"],
            )

        instance_type = st.text_input("Instance Type (optional)", placeholder="e.g., n2-standard-8")

        if st.form_submit_button("Add Node"):
            add_node(node_name, cpu_total, memory_total, max_pods, cloud_provider, instance_type)

    st.divider()
    st.subheader("Add Pod")

    with st.form("add_pod"):
        pod_name = st.text_input("Pod Name", value=f"pod-{len(st.session_state.cluster.pods) + 1}")
        namespace = st.text_input("Namespace", value="default")

        col1, col2 = st.columns(2)
        with col1:
            cpu_request = st.text_input("CPU Request", value="500m")
        with col2:
            memory_request = st.text_input("Memory Request", value="512Mi")

        col3, col4 = st.columns(2)
        with col3:
            replicas = st.number_input("Replicas", value=1, min_value=1)
        with col4:
            pod_type = st.selectbox("Type", ["deployment", "daemonset", "statefulset"])

        if st.form_submit_button("Add Pod"):
            add_pod(pod_name, namespace, cpu_request, memory_request, replicas, pod_type)


def render_file_upload():
    """Render file upload interface."""
    st.subheader("Upload Files")

    # Nodes file
    st.write("**Nodes (CSV/Excel)**")
    nodes_file = st.file_uploader(
        "Upload nodes file",
        type=["csv", "xlsx"],
        key="nodes_upload",
    )

    if nodes_file:
        if nodes_file.name.endswith(".csv"):
            nodes, errors = parse_csv(nodes_file.read(), "nodes")
        else:
            nodes, errors = parse_excel(nodes_file, "nodes")

        if errors:
            for error in errors:
                st.error(error)
        else:
            for node in nodes:
                st.session_state.cluster.add_node(node)
            st.success(f"Added {len(nodes)} nodes")

    # Pods file
    st.write("**Pods (CSV/Excel)**")
    pods_file = st.file_uploader(
        "Upload pods file",
        type=["csv", "xlsx"],
        key="pods_upload",
    )

    if pods_file:
        if pods_file.name.endswith(".csv"):
            pods, errors = parse_csv(pods_file.read(), "pods")
        else:
            pods, errors = parse_excel(pods_file, "pods")

        if errors:
            for error in errors:
                st.error(error)
        else:
            for pod in pods:
                st.session_state.cluster.add_pod(pod)
            st.success(f"Added {len(pods)} pods")

    # Sample format
    with st.expander("CSV Format Examples"):
        st.code("""# nodes.csv
name,cpu_total,memory_total,max_pods,cloud_provider
node-1,8,32Gi,110,gcp
node-2,16,64Gi,110,gcp

# pods.csv
name,namespace,cpu_request,memory_request,replicas,type
api-server,default,500m,1Gi,3,deployment
cache,default,250m,512Mi,2,deployment
logging,kube-system,100m,128Mi,1,daemonset""", language="csv")


def render_templates():
    """Render DaemonSet templates."""
    st.subheader("DaemonSet Templates")

    categories = get_template_categories()
    selected_category = st.selectbox("Category", ["all"] + categories)

    templates = get_daemonset_templates(
        None if selected_category == "all" else selected_category
    )

    for template in templates:
        with st.container():
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**{template['name']}**")
                st.caption(f"{template.get('description', '')} | {template['cpu_request']} / {template['memory_request']}")
            with col2:
                if st.button("Add", key=f"add_{template['name']}"):
                    pod_data = template.copy()
                    pod_data["type"] = "daemonset"
                    pod = Pod.from_dict(pod_data)
                    st.session_state.cluster.add_pod(pod)
                    st.success(f"Added {template['name']}")
                    st.rerun()


def render_overhead_settings():
    """Render system overhead configuration."""
    # Get current overhead from first node or use defaults
    if st.session_state.cluster.nodes:
        overhead = st.session_state.cluster.nodes[0].overhead
    else:
        overhead = SystemOverhead()

    st.caption("These values are subtracted from node capacity")

    kubelet_cpu = st.number_input("Kubelet CPU (m)", value=int(overhead.kubelet_cpu), min_value=0)
    kubelet_mem = st.number_input("Kubelet Memory (Mi)", value=overhead.kubelet_memory, min_value=0)
    runtime_cpu = st.number_input("Runtime CPU (m)", value=int(overhead.runtime_cpu), min_value=0)
    runtime_mem = st.number_input("Runtime Memory (Mi)", value=overhead.runtime_memory, min_value=0)
    os_cpu = st.number_input("OS Reserved CPU (m)", value=int(overhead.os_reserved_cpu), min_value=0)
    os_mem = st.number_input("OS Reserved Memory (Mi)", value=overhead.os_reserved_memory, min_value=0)
    eviction_mem = st.number_input("Eviction Threshold (Mi)", value=overhead.eviction_threshold_memory, min_value=0)

    if st.button("Apply to All Nodes"):
        new_overhead = SystemOverhead(
            kubelet_cpu=kubelet_cpu,
            kubelet_memory=kubelet_mem,
            runtime_cpu=runtime_cpu,
            runtime_memory=runtime_mem,
            os_reserved_cpu=os_cpu,
            os_reserved_memory=os_mem,
            eviction_threshold_memory=eviction_mem,
        )
        for node in st.session_state.cluster.nodes:
            node.overhead = new_overhead
        st.success("Applied to all nodes")
        st.rerun()


def render_main_content():
    """Render main visualization area."""
    cluster = st.session_state.cluster

    # Summary metrics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Nodes", cluster.total_nodes)
    with col2:
        st.metric("Total Pods", cluster.total_pods)
    with col3:
        st.metric("Scheduled", cluster.scheduled_pods)
    with col4:
        st.metric("Unscheduled", cluster.unscheduled_pods)

    if cluster.total_nodes == 0:
        st.info("👈 Add nodes and pods using the sidebar to get started")
        return

    # Tabs for different views
    tab1, tab2, tab3 = st.tabs(["🧱 Tetris View", "📊 Charts", "📋 Details"])

    with tab1:
        render_tetris_view()

    with tab2:
        render_charts()

    with tab3:
        render_details()


def render_tetris_view():
    """Render Tetris-style visualization."""
    cluster = st.session_state.cluster

    if not cluster.nodes:
        st.info("No nodes to display")
        return

    col1, col2 = st.columns([3, 1])
    with col2:
        show_by = st.radio("Size blocks by", ["cpu", "memory"], horizontal=True)

    visualizer = TetrisVisualizer()
    fig = visualizer.visualize_cluster(cluster, show_by=show_by)
    st.plotly_chart(fig, use_container_width=True)


def render_charts():
    """Render analytical charts."""
    cluster = st.session_state.cluster

    if not cluster.nodes:
        st.info("No data to display")
        return

    col1, col2 = st.columns(2)

    with col1:
        fig = create_pod_distribution_chart(cluster)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        fig = create_resource_comparison_chart(cluster)
        st.plotly_chart(fig, use_container_width=True)


def render_details():
    """Render detailed tables."""
    cluster = st.session_state.cluster

    st.subheader("Nodes")
    if cluster.nodes:
        node_data = [node.to_dict() for node in cluster.nodes]
        st.dataframe(node_data, use_container_width=True)
    else:
        st.info("No nodes")

    st.subheader("Pods")
    if cluster.pods:
        pod_data = [pod.to_dict() for pod in cluster.pods]
        st.dataframe(pod_data, use_container_width=True)
    else:
        st.info("No pods")


def add_node(name, cpu, memory, max_pods, provider, instance_type):
    """Add a node to the cluster."""
    try:
        node = Node.from_dict({
            "name": name,
            "cpu_total": cpu,
            "memory_total": memory,
            "max_pods": max_pods,
            "cloud_provider": provider,
            "instance_type": instance_type or None,
        })
        st.session_state.cluster.add_node(node)
        st.session_state.scheduled = False
        st.success(f"Added node: {name}")
        st.rerun()
    except Exception as e:
        st.error(f"Error adding node: {e}")


def add_pod(name, namespace, cpu, memory, replicas, pod_type):
    """Add a pod to the cluster."""
    try:
        pod = Pod.from_dict({
            "name": name,
            "namespace": namespace,
            "cpu_request": cpu,
            "memory_request": memory,
            "replicas": replicas,
            "type": pod_type,
        })
        st.session_state.cluster.add_pod(pod)
        st.session_state.scheduled = False
        st.success(f"Added pod: {name}")
        st.rerun()
    except Exception as e:
        st.error(f"Error adding pod: {e}")


def schedule_pods():
    """Run the scheduler."""
    cluster = st.session_state.cluster

    if not cluster.nodes:
        st.error("No nodes available")
        return

    if not cluster.pods:
        st.error("No pods to schedule")
        return

    scheduler = Scheduler(cluster)
    result = scheduler.schedule_all()

    st.session_state.scheduled = True

    if result.unscheduled:
        st.warning(f"Could not schedule {len(result.unscheduled)} pods")
    else:
        st.success(f"Scheduled {len(result.scheduled)} pods successfully")

    st.rerun()


def clear_all():
    """Clear all data."""
    st.session_state.cluster = Cluster(name="my-cluster")
    st.session_state.scheduled = False
    st.rerun()


if __name__ == "__main__":
    main()
