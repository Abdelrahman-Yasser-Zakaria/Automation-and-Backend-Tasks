# System Architecture

## Architecture Diagram

```mermaid
graph TD
    %% Client & API Gateway
    Client([Client / Frontend]) --> API_Gateway[API Gateway / Load Balancer]

    %% Microservices (FastAPI)
    subgraph FastAPI_Microservices [FastAPI Microservices Cluster]
        API_Gateway --> ServiceA[Service A]
        API_Gateway --> ServiceB[Service B]
        API_Gateway --> ServiceC[Service C]
    end

    %% Message Broker
    subgraph Message_Queue [Message Broker]
        ServiceA -- Publish Tasks --> RMQ((RabbitMQ Cluster))
        ServiceB -- Publish Tasks --> RMQ
        ServiceC -- Publish Tasks --> RMQ
    end

    %% Worker Nodes (Celery)
    subgraph Worker_Nodes [Celery Worker Cluster - Horizontal Scaling]
        RMQ -- Consume Tasks --> Worker1[Worker Node 1]
        RMQ -- Consume Tasks --> Worker2[Worker Node 2]
        RMQ -- Consume Tasks --> WorkerN[Worker Node N]
    end

    %% Databases
    subgraph Databases [Data Storage]
        FastAPI_Microservices --> PG_Primary[(PostgreSQL Primary)]
        Worker1 --> PG_Primary
        Worker2 --> PG_Primary
        WorkerN --> PG_Primary

        PG_Primary -. Replication .-> PG_Replica[(PostgreSQL Replica)]
    end

    %% Monitoring Stack
    subgraph Monitoring_Stack [Monitoring & Logging Stack]
        Prometheus[Prometheus]
        Grafana[Grafana]
        ELK[ELK / Loki Stack]

        Prometheus --> Grafana
    end

    %% Monitoring Integration Points
    FastAPI_Microservices -. Metrics / Health .-> Prometheus
    Worker_Nodes -. Metrics / Load .-> Prometheus
    RMQ -. Queue Depth / Health .-> Prometheus
    PG_Primary -. DB Metrics .-> Prometheus

    FastAPI_Microservices -. Error Logging .-> ELK
    Worker_Nodes -. Error Logging .-> ELK

    %% Failover & Recovery Mechanisms
    classDef failover stroke:#f00,stroke-dasharray: 5 5;
    
    API_Gateway -. Failover .-> Standby_Gateway[Standby API Gateway]:::failover
    PG_Primary -. Failover .-> PG_Replica:::failover
    RMQ -. Mirrored Queues .-> RMQ_Node2((RabbitMQ Node 2)):::failover
```

## Explanation of Architecture and Approach

This architecture is designed for **high availability, scalability, and robust asynchronous task processing**. Here's a breakdown of the chosen components and the rationale behind them:

### 1. Microservices (FastAPI)
- **Role:** Handles incoming HTTP requests from clients, performs synchronous operations, and delegates heavy or asynchronous tasks to the message queue.
- **Why FastAPI:** It is extremely fast, natively supports asynchronous programming (`asyncio`), and automatically generates API documentation (Swagger/OpenAPI). It's ideal for building lightweight, high-performance microservices.

### 2. Message Queue (RabbitMQ)
- **Role:** Acts as a buffer and distributor for tasks. It decouples the web API from the heavy processing logic.
- **Why RabbitMQ:** It is a mature, robust message broker that supports complex routing protocols. It ensures that if a worker fails, the message is not lost (message durability and acknowledgment) and can be picked up by another worker.

### 3. Worker Node Architecture (Celery)
- **Role:** Executes background jobs, long-running processes, or scheduled tasks picked up from RabbitMQ.
- **Why Celery:** It is the standard distributed task queue for Python. It integrates seamlessly with RabbitMQ and allows for **horizontal scaling**—you can easily spin up more worker nodes (Worker 1, 2... N) during high traffic periods to process tasks concurrently without changing any application logic.

### 4. SQL Database (PostgreSQL)
- **Role:** The primary persistent data store for the application and the workers.
- **Why PostgreSQL:** It is a powerful, open-source object-relational database system known for its reliability, feature robustness, and performance. It handles concurrent writes well, which is crucial when multiple microservices and worker nodes are interacting with the database simultaneously.

### 5. Monitoring Stack (System Health, Load, Error Logging)
- **Prometheus & Grafana:** Used for scraping metrics (CPU load, memory, request rates, queue depths) from FastAPI, Celery, and RabbitMQ. Grafana provides the visual dashboards.
- **ELK/Loki Stack:** Used for centralized logging. Microservices and workers push error logs here, making it easier to trace issues across distributed systems.
- **Integration Points:** Every critical component pushes or exposes metrics regarding its **Health** (is it up?), **Current Load** (how many tasks/requests are being processed?), and **Error Logging** (stack traces and application errors).

### 6. Failover and Recovery Mechanisms
- **Database Replication:** A Primary-Replica setup for PostgreSQL ensures that if the primary database goes down, the system can failover to the replica, minimizing data loss and downtime.
- **Queue Mirroring:** RabbitMQ is clustered (Node 1 and Node 2) with mirrored queues. If one RabbitMQ node crashes, the other takes over seamlessly without losing queued messages.
- **Worker Auto-Restarts:** Celery workers are typically managed by process managers (like Supervisor or Kubernetes deployments) that automatically restart them if they crash. If a worker dies mid-task, unacknowledged tasks are re-queued to other available workers.
- **API Gateway/Load Balancer:** A standby load balancer ensures traffic can be rerouted if the primary entry point fails.