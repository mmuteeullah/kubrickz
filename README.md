# Kubrickz

> Fit your pods like Tetris blocks

Kubrickz is a Kubernetes capacity visualization tool that helps you plan and optimize pod placement across your cluster nodes. It provides a Tetris-style visualization showing how pods with varying CPU and memory requirements fit within nodes.

## Features

- **Tetris-style Visualization**: See how pods pack into nodes like Tetris blocks
- **Multi-node Support**: Visualize entire clusters at once
- **Scheduling Constraints**: Supports taints, tolerations, node affinity, and more
- **DaemonSet Handling**: Auto-replicates DaemonSets across nodes
- **System Overhead**: Configurable kubelet, runtime, and OS resource reservations
- **File Import**: Load pod and node definitions from CSV or Excel files
- **GCP Instance Types**: Pre-configured GCP machine types

## Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/mmuteeullah/kubrickz.git
cd kubrickz

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Running

```bash
streamlit run app.py
```

Open your browser to `http://localhost:8501`

## Usage

### Manual Input

1. Add nodes using the sidebar form (specify CPU, memory, max pods)
2. Add pods with their resource requests
3. Click "Schedule Pods" to see the visualization

### File Upload

Upload CSV or Excel files with your node and pod definitions:

**nodes.csv**
```csv
name,cpu_total,memory_total,max_pods,cloud_provider
node-1,8,32Gi,110,gcp
node-2,16,64Gi,110,gcp
```

**pods.csv**
```csv
name,namespace,cpu_request,memory_request,replicas,type
api-server,default,500m,1Gi,3,deployment
cache,default,250m,512Mi,2,deployment
logging,kube-system,100m,128Mi,1,daemonset
```

### DaemonSet Templates

Use built-in templates for common DaemonSets:
- kube-proxy
- fluentd / fluent-bit
- datadog-agent
- node-exporter
- calico-node
- And more...

## Configuration

### System Overhead

Configure system resource reservations in the sidebar:

| Component | Default CPU | Default Memory |
|-----------|-------------|----------------|
| Kubelet | 100m | 100Mi |
| Container Runtime | 100m | 100Mi |
| OS Reserved | 100m | 500Mi |
| Eviction Threshold | - | 100Mi |

### Scheduling Constraints

Kubrickz supports:
- **Taints & Tolerations**
- **Node Selectors**
- **Node Affinity** (required and preferred)
- **Topology Spread Constraints**

## Roadmap

- [ ] Phase 1: Core visualization (current)
- [ ] Phase 2: Optimization suggestions
- [ ] Phase 3: Cost analysis and export features

See the [SPEC.md](../context/SPEC.md) for detailed roadmap.

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Format code
black .
ruff check --fix .
```

## License

MIT
