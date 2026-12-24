# LLM Inference API - System Architecture Diagram

## Overview
This document provides a comprehensive system architecture diagram for the LLM Inference Autoscaling system using Kubernetes, HPA, KEDA, and Redis.

## System Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        K6[K6 Load Generator<br/>k6-script.js]
        LOCUST[Locust Load Generator<br/>locustfile.py]
        CLIENT[External Clients]
    end

    subgraph "Kubernetes Cluster"
        subgraph "Ingress Layer"
            SVC[llm-api-svc<br/>Service: NodePort<br/>Port: 8000/30001]
        end

        subgraph "API Layer - FastAPI Service"
            API1[API Pod 1<br/>Role: api<br/>HPA: CPU-based]
            API2[API Pod 2<br/>Role: api<br/>HPA: CPU-based]
            APIN[API Pod N<br/>Role: api<br/>HPA: CPU-based<br/>Min: 1, Max: 8]
            
            API1 --> |"/infer"<br/>Enqueue Jobs| REDIS
            API2 --> |"/infer"<br/>Enqueue Jobs| REDIS
            APIN --> |"/infer"<br/>Enqueue Jobs| REDIS
        end

        subgraph "Message Queue Layer"
            REDIS[(Redis Server<br/>Port: 6379<br/>Queue: requests<br/>Metrics: metrics)]
        end

        subgraph "Worker Layer - Processing"
            W1[Worker Pod 1<br/>Role: worker<br/>KEDA: Queue-based]
            W2[Worker Pod 2<br/>Role: worker<br/>KEDA: Queue-based]
            WN[Worker Pod N<br/>Role: worker<br/>KEDA: Queue-based<br/>Min: 1, Max: 5]
            
            REDIS --> |BRPOP<br/>Blocking Pop| W1
            REDIS --> |BRPOP<br/>Blocking Pop| W2
            REDIS --> |BRPOP<br/>Blocking Pop| WN
            
            W1 --> |Update Metrics| REDIS
            W2 --> |Update Metrics| REDIS
            WN --> |Update Metrics| REDIS
        end

        subgraph "Autoscaling Layer"
            HPA[HorizontalPodAutoscaler<br/>llm-api-hpa<br/>Metric: CPU Utilization<br/>Target: 40%<br/>Scale Up: 200% per 5s<br/>Scale Down: 50% per 10s]
            
            KEDA[KEDA ScaledObject<br/>llm-worker-keda<br/>Metric: Redis Queue Length<br/>Target: 20 items<br/>Polling: 2s<br/>Cooldown: 10s]
            
            HPA --> |Scales| API1
            HPA --> |Scales| API2
            HPA --> |Scales| APIN
            
            KEDA --> |Scales| W1
            KEDA --> |Scales| W2
            KEDA --> |Scales| WN
            
            REDIS --> |Queue Metrics| KEDA
        end

        subgraph "Monitoring Layer"
            DASH[Streamlit Dashboard<br/>streamlit_app.py<br/>Metrics Visualization<br/>Real-time Monitoring]
            METRICS[Metrics Collector<br/>metrics_collector.py<br/>CSV Export]
            PLOT[Plot Results<br/>plot_results.py<br/>Analysis Visualization]
        end
    end

    subgraph "External Services"
        KUBECTL[kubectl CLI<br/>Kubernetes API<br/>HPA Metrics]
    end

    %% Client to API connections
    K6 --> |HTTP GET /infer| SVC
    LOCUST --> |HTTP GET /infer| SVC
    CLIENT --> |HTTP GET /infer| SVC
    SVC --> API1
    SVC --> API2
    SVC --> APIN

    %% Monitoring connections
    DASH --> |HTTP GET /stats| SVC
    DASH --> |kubectl get hpa| KUBECTL
    DASH --> |kubectl get deploy| KUBECTL
    METRICS --> |HTTP GET /stats| SVC
    METRICS --> |kubectl get deploy| KUBECTL
    METRICS --> PLOT

    %% Styling
    classDef apiLayer fill:#e1f5ff,stroke:#01579b,stroke-width:2px
    classDef workerLayer fill:#fff3e0,stroke:#e65100,stroke-width:2px
    classDef queueLayer fill:#f3e5f5,stroke:#4a148c,stroke-width:2px
    classDef autoscaleLayer fill:#e8f5e9,stroke:#1b5e20,stroke-width:2px
    classDef monitorLayer fill:#fce4ec,stroke:#880e4f,stroke-width:2px
    classDef clientLayer fill:#f1f8e9,stroke:#33691e,stroke-width:2px

    class API1,API2,APIN,SVC apiLayer
    class W1,W2,WN workerLayer
    class REDIS queueLayer
    class HPA,KEDA autoscaleLayer
    class DASH,METRICS,PLOT monitorLayer
    class K6,LOCUST,CLIENT clientLayer
```

## Component Details

### 1. Client Layer
- **K6 Load Generator**: Generates HTTP traffic with configurable stages
- **Locust Load Generator**: Python-based load testing framework
- **External Clients**: Any HTTP client making inference requests

### 2. API Layer (FastAPI)
- **Service**: `llm-api-svc` (NodePort, port 8000/30001)
- **Deployment**: `llm-api` with role="api"
- **Endpoints**:
  - `GET /` - Health check
  - `GET /health` - Health status
  - `GET /infer?query=...` - Enqueue inference job
  - `GET /stats` - Redis metrics
  - `GET /cpu?ms=...` - CPU load generation
- **Autoscaling**: HPA based on CPU utilization (40% target)

### 3. Message Queue Layer (Redis)
- **Service**: `redis` (ClusterIP, port 6379)
- **Data Structures**:
  - `requests` (List): Job queue (LPUSH/BRPOP)
  - `metrics` (Hash): System metrics (enqueued, processed, latency, errors)

### 4. Worker Layer
- **Deployment**: `llm-worker` with role="worker"
- **Function**: Processes jobs from Redis queue
- **Processing**: Simulates LLM inference (0.5-2.0s latency)
- **Autoscaling**: KEDA based on Redis queue length (target: 20 items)

### 5. Autoscaling Layer

#### HPA (HorizontalPodAutoscaler)
- **Target**: API deployment
- **Metric**: CPU utilization (40% of requested CPU)
- **Range**: 1-8 replicas
- **Scale Up**: 200% increase per 5 seconds
- **Scale Down**: 50% decrease per 10 seconds (with stabilization)

#### KEDA (ScaledObject)
- **Target**: Worker deployment
- **Metric**: Redis queue length
- **Range**: 1-5 replicas
- **Polling Interval**: 2 seconds
- **Cooldown Period**: 10 seconds
- **Trigger**: Queue length > 20 items

### 6. Monitoring Layer
- **Streamlit Dashboard**: Real-time visualization of:
  - CPU utilization vs API pods
  - Queue length vs worker pods
  - Hybrid load (60% CPU + 40% Queue)
  - SLA compliance (latency < 2000ms, queue < 100 items)
  - Cost analysis (₹0.08/min per API pod, ₹0.05/min per worker pod)
- **Metrics Collector**: CSV export of system metrics
- **Plot Results**: Analysis and visualization scripts

## Data Flow

### Request Flow
1. Client sends HTTP GET request to `/infer?query=...`
2. API pod receives request, generates job ID
3. API pod enqueues job to Redis queue (`LPUSH`)
4. API pod returns immediate response (202 - Queued)
5. Worker pod pulls job from queue (`BRPOP`)
6. Worker pod processes job (simulates LLM inference)
7. Worker pod updates metrics in Redis

### Autoscaling Flow

#### HPA (API Layer)
1. HPA monitors CPU utilization of API pods
2. If CPU > 40% target → scale up API pods
3. If CPU < 40% target (with stabilization) → scale down API pods
4. Scale events are logged and visualized in dashboard

#### KEDA (Worker Layer)
1. KEDA polls Redis queue length every 2 seconds
2. If queue length > 20 items → scale up worker pods
3. If queue length < 20 items (with cooldown) → scale down worker pods
4. Scale events are logged and visualized in dashboard

### Metrics Flow
1. API pods increment `enqueued` counter in Redis
2. Worker pods increment `processed` counter and update latency metrics
3. Dashboard fetches metrics via `/stats` endpoint
4. Dashboard queries Kubernetes API for replica counts
5. Dashboard visualizes metrics in real-time

## Resource Configuration

### API Pods
- **CPU Request**: 100m
- **CPU Limit**: 500m
- **Memory Request**: 128Mi
- **Memory Limit**: 256Mi

### Worker Pods
- **CPU Request**: 100m
- **CPU Limit**: 500m
- **Memory Request**: 128Mi
- **Memory Limit**: 256Mi

### Redis
- **Image**: redis:6
- **Port**: 6379
- **Replicas**: 1 (single instance)

## Technology Stack

- **API Framework**: FastAPI (Python)
- **Message Queue**: Redis
- **Container Orchestration**: Kubernetes
- **Autoscaling**: HPA (CPU) + KEDA (Queue)
- **Monitoring**: Streamlit Dashboard
- **Load Testing**: K6, Locust
- **Language**: Python 3.10

## Key Features

1. **Dual Autoscaling**: HPA for API layer (CPU-based) and KEDA for worker layer (queue-based)
2. **Asynchronous Processing**: Request-response decoupling via Redis queue
3. **Real-time Monitoring**: Streamlit dashboard with live metrics
4. **Cost Optimization**: Dynamic scaling based on actual load
5. **SLA Compliance**: Monitoring of latency and queue backlog
6. **Hybrid Load Calculation**: Combined CPU and queue utilization metrics

