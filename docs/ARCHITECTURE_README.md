# System Architecture Documentation

This directory contains comprehensive architecture documentation for the LLM Inference API system.

## Files Overview

### 1. `architecture_diagram.md`
- **Format**: Mermaid diagram
- **Description**: Interactive architecture diagram with detailed component relationships
- **Viewing**: 
  - GitHub/GitLab: Renders automatically
  - VS Code: Install "Markdown Preview Mermaid Support" extension
  - Online: Copy Mermaid code to [Mermaid Live Editor](https://mermaid.live)

### 2. `architecture_simplified.txt`
- **Format**: ASCII art diagram
- **Description**: Text-based architecture diagram that works in any text editor
- **Viewing**: Open in any text editor or terminal

### 3. `architecture.puml`
- **Format**: PlantUML diagram
- **Description**: UML-style architecture diagram
- **Viewing**: 
  - VS Code: Install "PlantUML" extension
  - Online: Use [PlantUML Web Server](http://www.plantuml.com/plantuml/uml/)
  - Command line: `plantuml architecture.puml`

## System Components

### Client Layer
- **K6 Load Generator**: HTTP load testing tool
- **Locust**: Python-based load testing framework
- **External Clients**: Any HTTP client making inference requests

### API Layer
- **Service**: `llm-api-svc` (NodePort, port 8000/30001)
- **Deployment**: `llm-api` with FastAPI
- **Autoscaling**: HPA based on CPU utilization
- **Endpoints**:
  - `GET /` - Root endpoint
  - `GET /health` - Health check
  - `GET /infer?query=...` - Enqueue inference job
  - `GET /stats` - System metrics
  - `GET /cpu?ms=...` - CPU load generation

### Message Queue Layer
- **Redis Server**: Message broker and metrics storage
- **Queue**: `requests` list (LPUSH/BRPOP pattern)
- **Metrics**: `metrics` hash (enqueued, processed, latency, errors)

### Worker Layer
- **Deployment**: `llm-worker` with FastAPI workers
- **Function**: Process jobs from Redis queue
- **Autoscaling**: KEDA based on Redis queue length
- **Processing**: Simulates LLM inference (0.5-2.0s latency)

### Autoscaling Layer
- **HPA**: CPU-based autoscaling for API pods (1-8 replicas)
- **KEDA**: Queue-based autoscaling for worker pods (1-5 replicas)

### Monitoring Layer
- **Streamlit Dashboard**: Real-time visualization
- **Metrics Collector**: CSV export of system metrics
- **Plot Results**: Analysis and visualization scripts

## Data Flow

### Request Flow
1. Client → API Service → API Pod
2. API Pod → Redis Queue (enqueue job)
3. API Pod → Client (immediate 202 response)
4. Worker Pod → Redis Queue (dequeue job)
5. Worker Pod → Process job → Update metrics

### Autoscaling Flow
1. **HPA**: Monitor CPU → Scale API pods
2. **KEDA**: Monitor queue → Scale worker pods

### Monitoring Flow
1. Dashboard → API `/stats` endpoint → Redis metrics
2. Dashboard → `kubectl` → Kubernetes metrics
3. Metrics Collector → Continuous data collection → CSV export

## Key Features

1. **Dual Autoscaling**: HPA (CPU) + KEDA (Queue)
2. **Asynchronous Processing**: Request-response decoupling
3. **Real-time Monitoring**: Streamlit dashboard
4. **Cost Optimization**: Dynamic scaling based on load
5. **SLA Compliance**: Latency and queue monitoring

## Technology Stack

- **API Framework**: FastAPI (Python 3.10)
- **Message Queue**: Redis 6
- **Container Orchestration**: Kubernetes
- **Autoscaling**: HPA + KEDA
- **Monitoring**: Streamlit
- **Load Testing**: K6, Locust

## Resource Configuration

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

## Viewing the Diagrams

### Mermaid Diagram (architecture_diagram.md)
```bash
# VS Code: Install extension "Markdown Preview Mermaid Support"
# Then open architecture_diagram.md and use preview

# Or use online editor
# Visit: https://mermaid.live
# Copy the mermaid code from architecture_diagram.md
```

### PlantUML Diagram (architecture.puml)
```bash
# Install PlantUML
npm install -g node-plantuml
# Or
sudo apt-get install plantuml

# Generate PNG
plantuml architecture.puml

# Or use VS Code extension "PlantUML"
# Or use online: http://www.plantuml.com/plantuml/uml/
```

### ASCII Diagram (architecture_simplified.txt)
```bash
# View in terminal
cat architecture_simplified.txt

# Or open in any text editor
```

## Additional Resources

- **Project Overview**: `project_overview.md`
- **Roadmap**: `roadmap.md`
- **Final Report**: `final_report.md`
- **Main README**: `../README.md`

## Architecture Highlights

1. **Separation of Concerns**: API layer handles requests, worker layer handles processing
2. **Scalability**: Independent scaling of API and worker layers
3. **Resilience**: Queue-based architecture handles load spikes
4. **Observability**: Comprehensive monitoring and metrics
5. **Cost Efficiency**: Dynamic scaling minimizes resource waste

