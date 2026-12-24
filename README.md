# LLM Inference API - Autoscaling System

A comprehensive Kubernetes-based autoscaling system for LLM inference workloads using HPA (Horizontal Pod Autoscaler) and KEDA (Kubernetes Event-Driven Autoscaling) with Redis as a message queue.

## 🏗️ Architecture

This system implements a dual autoscaling approach:
- **HPA**: CPU-based autoscaling for API pods (1-8 replicas)
- **KEDA**: Queue-based autoscaling for worker pods (1-5 replicas)

### 📊 System Architecture Diagrams

Comprehensive architecture documentation is available in the `docs/` directory:

- **[Architecture Diagram (Mermaid)](docs/architecture_diagram.md)** - Interactive diagram with detailed components
- **[Architecture Diagram (PlantUML)](docs/architecture.puml)** - UML-style diagram
- **[Architecture Diagram (ASCII)](docs/architecture_simplified.txt)** - Text-based diagram
- **[System Flow Diagrams](docs/system_flow_diagram.md)** - Request processing, autoscaling, and metrics flows
- **[Architecture README](docs/ARCHITECTURE_README.md)** - Complete architecture documentation

## 🚀 Features

- **Dual Autoscaling**: HPA for API layer (CPU-based) and KEDA for worker layer (queue-based)
- **Asynchronous Processing**: Request-response decoupling via Redis queue
- **Real-time Monitoring**: Streamlit dashboard with live metrics
- **Cost Optimization**: Dynamic scaling based on actual load
- **SLA Compliance**: Monitoring of latency and queue backlog
- **Hybrid Load Calculation**: Combined CPU and queue utilization metrics

## 📁 Project Structure

```
llm-inference-api/
├── api/                    # FastAPI application
│   ├── main.py            # Main application code
│   ├── Dockerfile         # Container image definition
│   └── requirements.txt   # Python dependencies
├── k8s/                   # Kubernetes manifests
│   ├── deployment.yaml    # API deployment
│   ├── deployment-worker.yaml  # Worker deployment
│   ├── service.yaml       # API service
│   ├── hpa.yaml          # HPA configuration
│   ├── keda.yaml         # KEDA configuration
│   └── redis.yaml        # Redis deployment
├── dashboard/             # Monitoring dashboard
│   ├── streamlit_app.py  # Streamlit dashboard
│   └── continuous_load.py # Load generation script
├── traffic/              # Load testing tools
│   ├── k6-script.js      # K6 load test script
│   └── locustfile.py     # Locust load test script
├── analysis/             # Analysis tools
│   ├── metrics_collector.py  # Metrics collection
│   └── results/          # Analysis results
│       └── plot_results.py   # Visualization scripts
└── docs/                 # Documentation
    ├── architecture_diagram.md      # Mermaid diagram
    ├── architecture.puml            # PlantUML diagram
    ├── architecture_simplified.txt  # ASCII diagram
    ├── system_flow_diagram.md       # Flow diagrams
    └── ARCHITECTURE_README.md       # Architecture docs
```

## 🛠️ Technology Stack

- **API Framework**: FastAPI (Python 3.10)
- **Message Queue**: Redis 6
- **Container Orchestration**: Kubernetes
- **Autoscaling**: HPA + KEDA
- **Monitoring**: Streamlit
- **Load Testing**: K6, Locust

## 📦 Components

### API Layer
- **Service**: `llm-api-svc` (NodePort, port 8000/30001)
- **Deployment**: `llm-api` with FastAPI
- **Endpoints**:
  - `GET /` - Root endpoint
  - `GET /health` - Health check
  - `GET /infer?query=...` - Enqueue inference job
  - `GET /stats` - System metrics
  - `GET /cpu?ms=...` - CPU load generation

### Worker Layer
- **Deployment**: `llm-worker` with FastAPI workers
- **Function**: Process jobs from Redis queue
- **Processing**: Simulates LLM inference (0.5-2.0s latency)

### Message Queue
- **Redis Server**: Message broker and metrics storage
- **Queue**: `requests` list (LPUSH/BRPOP pattern)
- **Metrics**: `metrics` hash (enqueued, processed, latency, errors)

### Autoscaling
- **HPA**: CPU-based autoscaling (40% target, 1-8 replicas)
- **KEDA**: Queue-based autoscaling (20 items target, 1-5 replicas)

### Monitoring
- **Streamlit Dashboard**: Real-time visualization
- **Metrics Collector**: CSV export of system metrics
- **Plot Results**: Analysis and visualization scripts

## 🔧 Configuration

### API Pods
- CPU: 100m request, 500m limit
- Memory: 128Mi request, 256Mi limit
- Replicas: 1-8 (HPA controlled)

### Worker Pods
- CPU: 100m request, 500m limit
- Memory: 128Mi request, 256Mi limit
- Replicas: 1-5 (KEDA controlled)

### Redis
- Image: redis:6
- Port: 6379
- Replicas: 1

## 🚀 Quick Start

### Prerequisites
- Kubernetes cluster
- KEDA installed
- kubectl configured
- Docker for building images

### Deployment

1. **Build Docker image**:
```bash
cd api
docker build -t llm-api:latest .
```

2. **Load image to cluster** (for local clusters):
```bash
kind load docker-image llm-api:latest
# or
docker save llm-api:latest | kubectl apply -f -
```

3. **Deploy Redis**:
```bash
kubectl apply -f k8s/redis.yaml
```

4. **Deploy API**:
```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

5. **Deploy Workers**:
```bash
kubectl apply -f k8s/deployment-worker.yaml
```

6. **Deploy Autoscaling**:
```bash
kubectl apply -f k8s/hpa.yaml
kubectl apply -f k8s/keda.yaml
```

### Running the Dashboard

```bash
cd dashboard
streamlit run streamlit_app.py
```

### Load Testing

**Using K6**:
```bash
cd traffic
k6 run k6-script.js
```

**Using Locust**:
```bash
cd traffic
locust -f locustfile.py
```

## 📊 Monitoring

### Dashboard Metrics
- CPU utilization vs API pods
- Queue length vs worker pods
- Hybrid load (60% CPU + 40% Queue)
- SLA compliance (latency < 2000ms, queue < 100 items)
- Cost analysis (₹0.08/min API, ₹0.05/min Worker)

### API Metrics
- `GET /stats` - Returns Redis metrics including:
  - `queue_length` - Current queue length
  - `enqueued` - Total jobs enqueued
  - `processed` - Total jobs processed
  - `lat_sum_ms` - Sum of latency in milliseconds
  - `lat_count` - Number of latency measurements
  - `errors` - Total errors

## 🔍 Architecture Details

For detailed architecture information, see:
- [Architecture Documentation](docs/ARCHITECTURE_README.md)
- [System Architecture Diagram](docs/architecture_diagram.md)
- [System Flow Diagrams](docs/system_flow_diagram.md)

## 📈 Autoscaling Behavior

### HPA (API Layer)
- **Metric**: CPU utilization (40% of requested CPU)
- **Scale Up**: 200% increase per 5 seconds
- **Scale Down**: 50% decrease per 10 seconds
- **Range**: 1-8 replicas

### KEDA (Worker Layer)
- **Metric**: Redis queue length (20 items target)
- **Polling Interval**: 2 seconds
- **Cooldown Period**: 10 seconds
- **Range**: 1-5 replicas

## 🧪 Testing

### Health Check
```bash
kubectl exec -it <pod-name> -- wget -qO- http://llm-api-svc:8000/health
```

### Send Test Request
```bash
curl http://localhost:30001/infer?query=test
```

### Check Metrics
```bash
curl http://localhost:30001/stats
```

## 📝 License

This project is part of an AI DevOps course assignment.

## 🤝 Contributing

This is an educational project. For questions or issues, please refer to the documentation in the `docs/` directory.

## 📚 Additional Resources

- [Project Overview](docs/project_overview.md)
- [Roadmap](docs/roadmap.md)
- [Final Report](docs/final_report.md)

