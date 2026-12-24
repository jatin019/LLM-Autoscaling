# System Flow Diagrams

## Request Processing Flow

```mermaid
sequenceDiagram
    participant Client
    participant API_Service
    participant API_Pod
    participant Redis
    participant Worker_Pod
    participant HPA
    participant KEDA

    Client->>API_Service: GET /infer?query=...
    API_Service->>API_Pod: Route request
    API_Pod->>API_Pod: Generate job_id
    API_Pod->>Redis: LPUSH job to queue
    API_Pod->>Redis: HINCRBY enqueued +1
    API_Pod->>Client: 202 Response (Queued)
    
    Note over API_Pod,HPA: HPA monitors CPU
    API_Pod->>HPA: CPU metrics
    HPA->>HPA: Check CPU > 40%?
    alt CPU High
        HPA->>API_Pod: Scale up replicas
    end
    
    Note over Redis,KEDA: KEDA monitors queue
    Redis->>KEDA: Queue length metrics
    KEDA->>KEDA: Check queue > 20 items?
    alt Queue High
        KEDA->>Worker_Pod: Scale up replicas
    end
    
    Worker_Pod->>Redis: BRPOP job from queue
    Worker_Pod->>Worker_Pod: Process job (0.5-2.0s)
    Worker_Pod->>Redis: HINCRBY processed +1
    Worker_Pod->>Redis: HINCRBY lat_sum_ms +latency
    Worker_Pod->>Redis: HINCRBY lat_count +1
```

## Autoscaling Decision Flow

```mermaid
flowchart TD
    Start([System Running]) --> MonitorCPU{HPA: Monitor<br/>CPU Utilization}
    MonitorCPU --> CheckCPU{CPU > 40%?}
    CheckCPU -->|Yes| ScaleUpAPI[Scale Up API Pods<br/>200% per 5s<br/>Max: 8 replicas]
    CheckCPU -->|No| CheckCPULow{CPU < 40%<br/>for 10s?}
    CheckCPULow -->|Yes| ScaleDownAPI[Scale Down API Pods<br/>50% per 10s<br/>Min: 1 replica]
    CheckCPULow -->|No| MonitorQueue
    ScaleUpAPI --> MonitorQueue
    ScaleDownAPI --> MonitorQueue
    
    MonitorQueue{KEDA: Monitor<br/>Queue Length} --> CheckQueue{Queue > 20 items?}
    CheckQueue -->|Yes| ScaleUpWorker[Scale Up Worker Pods<br/>Polling: 2s<br/>Max: 5 replicas]
    CheckQueue -->|No| CheckQueueLow{Queue < 20 items<br/>for 10s?}
    CheckQueueLow -->|Yes| ScaleDownWorker[Scale Down Worker Pods<br/>Cooldown: 10s<br/>Min: 1 replica]
    CheckQueueLow -->|No| MonitorCPU
    ScaleUpWorker --> MonitorCPU
    ScaleDownWorker --> MonitorCPU
```

## Metrics Collection Flow

```mermaid
flowchart LR
    subgraph "Data Sources"
        API[API Pods]
        Worker[Worker Pods]
        Redis[(Redis)]
        K8s[Kubernetes API]
    end
    
    subgraph "Metrics Storage"
        RedisMetrics[(Redis Metrics Hash)]
        K8sMetrics[K8s Metrics API]
    end
    
    subgraph "Collection"
        Stats[GET /stats]
        Kubectl[kubectl commands]
    end
    
    subgraph "Monitoring"
        Dashboard[Streamlit Dashboard]
        Collector[Metrics Collector]
        Plot[Plot Results]
    end
    
    API -->|Update metrics| RedisMetrics
    Worker -->|Update metrics| RedisMetrics
    RedisMetrics --> Stats
    Stats --> Dashboard
    Stats --> Collector
    
    K8s --> K8sMetrics
    K8sMetrics --> Kubectl
    Kubectl --> Dashboard
    
    Collector -->|CSV export| Plot
    Dashboard -->|Visualize| Dashboard
    Plot -->|Generate charts| Plot
```

## Load Testing Flow

```mermaid
sequenceDiagram
    participant K6 as K6 Load Generator
    participant Locust as Locust
    participant API as API Service
    participant Redis as Redis Queue
    participant Workers as Worker Pods
    participant HPA
    participant KEDA

    Note over K6,Locust: Load Testing Phase
    K6->>API: Ramp up: 10 users
    Locust->>API: Ramp up: 10 users
    API->>Redis: Enqueue jobs
    Redis->>Workers: Jobs accumulate
    Workers->>Redis: Process jobs
    
    Note over K6,Locust: Load Increase Phase
    K6->>API: Ramp up: 50 users
    Locust->>API: Ramp up: 50 users
    API->>HPA: CPU increases
    HPA->>API: Scale up API pods
    Redis->>KEDA: Queue length increases
    KEDA->>Workers: Scale up worker pods
    
    Note over K6,Locust: Peak Load Phase
    K6->>API: Ramp up: 120 users
    Locust->>API: Ramp up: 120 users
    API->>HPA: CPU at peak
    HPA->>API: Max replicas (8)
    Redis->>KEDA: Queue at peak
    KEDA->>Workers: Max replicas (5)
    
    Note over K6,Locust: Load Decrease Phase
    K6->>API: Ramp down: 0 users
    Locust->>API: Ramp down: 0 users
    API->>HPA: CPU decreases
    HPA->>API: Scale down API pods
    Redis->>KEDA: Queue drains
    KEDA->>Workers: Scale down worker pods
```

## Cost Optimization Flow

```mermaid
flowchart TD
    Start([System Start]) --> InitialLoad{Current Load}
    InitialLoad --> LowLoad[Low Load<br/>1 API pod<br/>1 Worker pod<br/>Cost: ₹0.13/min]
    InitialLoad --> MediumLoad[Medium Load<br/>2-4 API pods<br/>2-3 Worker pods<br/>Cost: ₹0.26-0.47/min]
    InitialLoad --> HighLoad[High Load<br/>5-8 API pods<br/>4-5 Worker pods<br/>Cost: ₹0.60-0.89/min]
    
    LowLoad --> Monitor1[Monitor Metrics]
    MediumLoad --> Monitor2[Monitor Metrics]
    HighLoad --> Monitor3[Monitor Metrics]
    
    Monitor1 --> CheckSLA1{SLA Met?}
    Monitor2 --> CheckSLA2{SLA Met?}
    Monitor3 --> CheckSLA3{SLA Met?}
    
    CheckSLA1 -->|Yes| Optimize1[Maintain Current Scale]
    CheckSLA1 -->|No| ScaleUp1[Scale Up]
    CheckSLA2 -->|Yes| Optimize2[Maintain Current Scale]
    CheckSLA2 -->|No| ScaleUp2[Scale Up]
    CheckSLA3 -->|Yes| Optimize3[Maintain Current Scale]
    CheckSLA3 -->|No| ScaleUp3[Scale Up]
    
    ScaleUp1 --> Monitor1
    ScaleUp2 --> Monitor2
    ScaleUp3 --> Monitor3
    Optimize1 --> Monitor1
    Optimize2 --> Monitor2
    Optimize3 --> Monitor3
    
    Monitor1 --> ScaleDown1{Load Decreased?}
    Monitor2 --> ScaleDown2{Load Decreased?}
    Monitor3 --> ScaleDown3{Load Decreased?}
    
    ScaleDown1 -->|Yes| LowLoad
    ScaleDown2 -->|Yes| MediumLoad
    ScaleDown3 -->|Yes| MediumLoad
    
    Note1[Cost per API Pod: ₹0.08/min<br/>Cost per Worker Pod: ₹0.05/min]
    Note2[SLA Targets:<br/>Latency < 2000ms<br/>Queue < 100 items]
```

## Error Handling Flow

```mermaid
flowchart TD
    Start([Request Received]) --> Validate{Valid Request?}
    Validate -->|No| Error400[400 Bad Request]
    Validate -->|Yes| Enqueue[Enqueue to Redis]
    
    Enqueue --> RedisCheck{Redis Available?}
    RedisCheck -->|No| Error503[503 Service Unavailable]
    RedisCheck -->|Yes| Success202[202 Accepted]
    
    WorkerDequeue[Worker: Dequeue Job] --> Process{Process Job}
    Process -->|Success| UpdateMetrics[Update Metrics<br/>processed +1<br/>latency updated]
    Process -->|Error| UpdateError[Update Metrics<br/>errors +1]
    
    UpdateMetrics --> CheckQueue{Queue Length}
    UpdateError --> CheckQueue
    
    CheckQueue --> HighQueue{Queue > 20?}
    HighQueue -->|Yes| ScaleWorkers[KEDA: Scale Up Workers]
    HighQueue -->|No| MonitorQueue[Monitor Queue]
    
    ScaleWorkers --> MonitorQueue
    MonitorQueue --> End([Continue Processing])
    
    Error400 --> End
    Error503 --> Retry{Retry?}
    Retry -->|Yes| Enqueue
    Retry -->|No| End
```

## Hybrid Load Calculation

```mermaid
flowchart LR
    subgraph "Input Metrics"
        CPU[CPU Utilization<br/>% of requested CPU]
        Queue[Queue Utilization<br/>% of target queue length]
    end
    
    subgraph "Weighted Calculation"
        Weight1[60% Weight]
        Weight2[40% Weight]
        Multiply1[CPU × 0.6]
        Multiply2[Queue × 0.4]
    end
    
    subgraph "Output"
        Hybrid[Hybrid Load Index<br/>0-100%]
        Prediction[Predicted Load<br/>Rolling Average]
    end
    
    CPU --> Weight1
    Queue --> Weight2
    Weight1 --> Multiply1
    Weight2 --> Multiply2
    Multiply1 --> Hybrid
    Multiply2 --> Hybrid
    Hybrid --> Prediction
    
    Note1[Hybrid Load = 0.6 × CPU + 0.4 × Queue]
    Note2[Prediction = Rolling average of last 5 values]
```

