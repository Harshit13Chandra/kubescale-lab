# KubeScale Lab

A local Kubernetes observability and scaling laboratory built with **Docker, Kubernetes, Kind, FastAPI, React, and the Kubernetes Python client**.

KubeScale Lab demonstrates how a containerized application behaves inside a Kubernetes cluster while providing a local web dashboard to observe cluster health, application replicas, CPU utilization, Horizontal Pod Autoscaling, and rolling deployments.

The entire project runs locally on a Mac without deploying the dashboard itself into Kubernetes.

---

## Overview

KubeScale Lab was created as a practical demonstration of core containerization and Kubernetes concepts.

The project contains:

- A containerized FastAPI application
- A 3-node Kubernetes cluster running locally with Kind
- Kubernetes Deployment and Service resources
- Manual horizontal scaling
- Horizontal Pod Autoscaling (HPA) based on CPU utilization
- CPU load generation to trigger autoscaling
- Rolling updates between application versions
- Kubernetes readiness and liveness probes
- A local FastAPI Dashboard API
- A React-based monitoring dashboard
- Live information retrieved directly from the local Kubernetes cluster

The project is designed to make Kubernetes behavior visible rather than relying only on command-line output.

---

## Architecture

```text
                         ┌──────────────────────────────┐
                         │        React Dashboard       │
                         │       localhost:5173        │
                         └──────────────┬───────────────┘
                                        │
                                        │ HTTP
                                        ▼
                         ┌──────────────────────────────┐
                         │    Dashboard API (FastAPI)   │
                         │       localhost:8080         │
                         │                              │
                         │ Kubernetes Python Client     │
                         └──────────────┬───────────────┘
                                        │
                                        │ Kubernetes API
                                        ▼
                 ┌─────────────────────────────────────────────┐
                 │              Kind Cluster                   │
                 │              kubescale                      │
                 │                                             │
                 │  ┌───────────────────────────────────────┐  │
                 │  │         Control Plane                 │  │
                 │  └───────────────────────────────────────┘  │
                 │                                             │
                 │  ┌────────────────┐  ┌────────────────┐    │
                 │  │    Worker      │  │    Worker2     │    │
                 │  │                │  │                │    │
                 │  │ App Pods       │  │ App Pods       │    │
                 │  │ kubescale-app  │  │ kubescale-app  │    │
                 │  └────────────────┘  └────────────────┘    │
                 └─────────────────────────────────────────────┘

                         ▲
                         │
                  CPU workload
                         │
                  ┌──────┴──────┐
                  │ Load Generator│
                  └──────────────┘
```

### Important design decision

The **dashboard is intentionally NOT deployed into Kubernetes**.

The dashboard and Dashboard API run directly on the local machine.

Only the demonstration application runs inside the Kind Kubernetes cluster.

This keeps the monitoring layer independent from the system it is observing.

---

## Technology Stack

| Component | Technology |
|---|---|
| Application | Python + FastAPI |
| Application server | Uvicorn |
| Containerization | Docker |
| Kubernetes | Kubernetes |
| Local cluster | Kind |
| Kubernetes API integration | Kubernetes Python Client |
| Dashboard API | FastAPI |
| Frontend | React |
| Frontend tooling | Vite |
| Autoscaling | Kubernetes HPA |
| Metrics | Metrics Server |
| Cluster architecture | 1 control plane + 2 workers |
| Container runtime | Docker |

---

## Project Structure

```text
kubescale-lab/
│
├── app/
│   ├── app/
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .dockerignore
│
├── dashboard/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── public/
│   ├── package.json
│   └── vite.config.js
│
├── dashboard-api/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py
│   ├── requirements.txt
│   └── .env
│
├── k8s/
│   ├── kind/
│   │   └── cluster.yaml
│   ├── app-deployment.yaml
│   ├── service.yaml
│   └── autoscaling/
│       └── hpa.yaml
│
├── load-generator/
│   └── load.py
│
├── artifacts/
│   ├── deployment-scaled.txt
│   ├── hpa-autoscaling.txt
│   ├── pod-resource-usage.txt
│   └── pods-scaled.txt
│
├── demo.txt
├── .gitignore
└── README.md
```

---

# Kubernetes Environment

The project uses a local Kind cluster with three Kubernetes nodes:

```text
kubescale-control-plane
kubescale-worker
kubescale-worker2
```

The cluster uses Kubernetes `v1.37.0` and runs on ARM64.

The application is deployed into the:

```text
kubescale
```

namespace.

---

## Application

The demonstration application is a FastAPI service called:

```text
KubeScale Demo App
```

It exposes several endpoints.

### Health check

```text
GET /health
```

Returns:

```json
{
  "status": "healthy"
}
```

### Instance information

```text
GET /info
```

Returns information about the application version and the Kubernetes Pod serving the request.

Example:

```json
{
  "application": "KubeScale Demo App",
  "version": "v1.0.0",
  "pod_name": "kubescale-app-...",
  "hostname": "kubescale-app-..."
}
```

This makes it possible to demonstrate that different requests can be served by different Kubernetes Pods.

### CPU workload

```text
GET /work?iterations=500000
```

The endpoint intentionally performs CPU-intensive work.

This is used to generate CPU load for demonstrating Kubernetes HPA.

---

# Docker

Two application versions are available:

```text
kubescale-app:v1.0.0
kubescale-app:v2.0.0
```

The application version is injected through the Docker build argument:

```bash
docker build \
  -f app/Dockerfile \
  --build-arg APP_VERSION=v1.0.0 \
  -t kubescale-app:v1.0.0 \
  app
```

and:

```bash
docker build \
  -f app/Dockerfile \
  --build-arg APP_VERSION=v2.0.0 \
  -t kubescale-app:v2.0.0 \
  app
```

Because Kind uses container nodes, the images are loaded into the cluster:

```bash
kind load docker-image kubescale-app:v1.0.0 kubescale-app:v2.0.0 --name kubescale
```

---

# Kubernetes Deployment

The application is deployed using a Kubernetes Deployment.

The Deployment defines:

- Desired replica count
- Rolling update strategy
- CPU and memory requests
- CPU and memory limits
- Readiness probe
- Liveness probe
- Pod identity through the Kubernetes Downward API

The application uses:

```yaml
resources:
  requests:
    cpu: 100m
    memory: 128Mi
  limits:
    cpu: 500m
    memory: 256Mi
```

The CPU request is important because Kubernetes HPA calculates CPU utilization relative to the requested CPU.

---

# Kubernetes Service

The application is exposed internally through a Kubernetes `ClusterIP` Service.

```text
kubescale-app
```

The Service provides a stable endpoint while Kubernetes Pods can be created and destroyed dynamically.

---

# Manual Scaling

Kubernetes allows the application to be scaled manually.

For example:

```bash
kubectl scale deployment kubescale-app \
  --replicas=4 \
  -n kubescale
```

The Deployment then creates additional Pods.

The result can be observed using:

```bash
kubectl get pods -n kubescale -o wide
```

and in the KubeScale Dashboard.

This demonstrates horizontal scaling at the Deployment level.

---

# Horizontal Pod Autoscaling

KubeScale Lab also demonstrates automatic horizontal scaling using Kubernetes HPA.

The configured range is:

```text
Minimum replicas: 2
Maximum replicas: 8
CPU target: 50%
```

The HPA monitors CPU utilization and changes the number of application Pods according to workload.

Check the HPA with:

```bash
kubectl get hpa -n kubescale
```

Example:

```text
NAME            REFERENCE                  TARGETS    MINPODS   MAXPODS   REPLICAS
kubescale-app   Deployment/kubescale-app   251%/50%  2         8         4
```

---

# Load Generator

The project contains a Python load generator that repeatedly calls the CPU-intensive application endpoint.

The workload increases CPU utilization inside the application Pods.

This allows HPA behavior to be demonstrated without using an external cloud environment.

The typical demonstration flow is:

```text
Normal workload
      │
      ▼
CPU utilization increases
      │
      ▼
HPA detects utilization above target
      │
      ▼
Deployment increases replicas
      │
      ▼
More Pods become Ready
      │
      ▼
CPU load is distributed across Pods
```

---

# Rolling Updates

KubeScale Lab demonstrates Kubernetes rolling updates using two application versions.

Initial deployment:

```text
kubescale-app:v1.0.0
```

Updated deployment:

```text
kubescale-app:v2.0.0
```

The Deployment uses:

```yaml
strategy:
  type: RollingUpdate
  rollingUpdate:
    maxSurge: 1
    maxUnavailable: 0
```

This allows Kubernetes to gradually replace old Pods with new Pods while maintaining application availability.

Deployment history can be inspected with:

```bash
kubectl rollout history deployment/kubescale-app \
  -n kubescale
```

The rollout can be monitored using:

```bash
kubectl rollout status deployment/kubescale-app \
  -n kubescale
```

A previous version can be restored with:

```bash
kubectl rollout undo deployment/kubescale-app \
  -n kubescale
```

---

# KubeScale Dashboard

The dashboard is a React application that runs locally.

It communicates with the local Dashboard API.

The Dashboard API communicates with the Kubernetes API server using the Kubernetes Python client.

The dashboard provides visibility into:

### Cluster

- Cluster name
- Kubernetes context
- Number of nodes
- Node readiness
- Node roles
- Kubernetes version
- Architecture

### Deployment

- Desired replicas
- Ready replicas
- Available replicas
- Updated replicas
- Application image
- Application version

### HPA

- Current replicas
- Minimum replicas
- Maximum replicas
- CPU utilization
- CPU target

### Pods

- Pod name
- Pod status
- Node
- Pod IP
- Container image
- Restart count
- Creation time

The dashboard therefore provides a visual representation of the same Kubernetes state that can also be inspected through `kubectl`.

---

# Running the Project

## Prerequisites

Install:

- Docker Desktop
- Kind
- kubectl
- Python 3
- Node.js and npm

Verify:

```bash
docker --version
kind --version
kubectl version --client
python3 --version
node --version
npm --version
```

---

## 1. Start Docker

Make sure Docker Desktop is running.

Verify:

```bash
docker info
```

---

## 2. Create the Kind Cluster

```bash
kind create cluster \
  --config k8s/kind/cluster.yaml \
  --name kubescale
```

Verify:

```bash
kubectl get nodes
```

---

## 3. Build the Application Images

```bash
docker build \
  -f app/Dockerfile \
  --build-arg APP_VERSION=v1.0.0 \
  -t kubescale-app:v1.0.0 \
  app
```

```bash
docker build \
  -f app/Dockerfile \
  --build-arg APP_VERSION=v2.0.0 \
  -t kubescale-app:v2.0.0 \
  app
```

---

## 4. Load Images into Kind

```bash
kind load docker-image \
  kubescale-app:v1.0.0 \
  kubescale-app:v2.0.0 \
  --name kubescale
```

---

## 5. Create the Namespace

```bash
kubectl create namespace kubescale
```

If it already exists, this step can be skipped.

---

## 6. Deploy the Application

```bash
kubectl apply -f k8s/app-deployment.yaml
kubectl apply -f k8s/service.yaml
```

Verify:

```bash
kubectl get deployment -n kubescale
kubectl get pods -n kubescale -o wide
```

---

## 7. Enable HPA

Make sure Metrics Server is available, then apply:

```bash
kubectl apply -f k8s/autoscaling/hpa.yaml
```

Verify:

```bash
kubectl get hpa -n kubescale
```

---

# Starting the Dashboard

The dashboard has two independent local processes.

## Dashboard API

From the project root:

```bash
source .venv/bin/activate
```

Then:

```bash
uvicorn app.main:app \
  --app-dir dashboard-api \
  --host 127.0.0.1 \
  --port 8080 \
  --reload
```

The API is available at:

```text
http://127.0.0.1:8080
```

Swagger documentation:

```text
http://127.0.0.1:8080/docs
```

---

## React Dashboard

Open another terminal:

```bash
cd dashboard
npm install
npm run dev
```

The dashboard will normally be available at:

```text
http://localhost:5173
```

The dashboard remains on the local machine and is not deployed into Kubernetes.

---

# Demonstration

KubeScale Lab is designed around three main demonstrations.

## 1. Manual Scaling

Start with:

```text
2 Pods
```

Then run:

```bash
kubectl scale deployment kubescale-app \
  --replicas=4 \
  -n kubescale
```

Observe the dashboard as additional Pods appear.

Then scale again:

```bash
kubectl scale deployment kubescale-app \
  --replicas=6 \
  -n kubescale
```

The dashboard should display the updated replica count and Pod information.

---

## 2. Automatic Scaling

Apply the HPA:

```bash
kubectl apply -f k8s/autoscaling/hpa.yaml
```

Start the load generator.

Observe:

```text
CPU utilization ↑
        ↓
HPA target exceeded
        ↓
Replica count ↑
        ↓
New Pods created
        ↓
Pods become Ready
```

The HPA can be monitored directly:

```bash
kubectl get hpa -n kubescale --watch
```

The dashboard provides the visual representation of this behavior.

---

## 3. Rolling Update

Start with:

```text
v1.0.0
```

Update the Deployment to:

```text
v2.0.0
```

Then monitor:

```bash
kubectl rollout status deployment/kubescale-app \
  -n kubescale
```

and:

```bash
kubectl get pods -n kubescale -o wide
```

The old Pods are gradually replaced by new Pods.

The dashboard can be used to observe the change in application image and Pod state.

---

# Key Kubernetes Concepts Demonstrated

This project demonstrates the following concepts in a practical environment:

- Containers
- Docker images
- Dockerfile
- Containerized applications
- Kubernetes clusters
- Kind
- Nodes
- Namespaces
- Pods
- Deployments
- ReplicaSets
- Services
- ClusterIP
- Resource requests
- Resource limits
- Readiness probes
- Liveness probes
- Kubernetes Downward API
- Manual horizontal scaling
- Horizontal Pod Autoscaling
- Metrics Server
- CPU-based autoscaling
- Rolling updates
- Deployment revision history
- Rollbacks
- Kubernetes API
- Kubernetes Python client
- React-based cluster observability

---

# Why This Project?

Traditional Kubernetes demonstrations often rely heavily on terminal commands.

KubeScale Lab adds a visual observability layer so that changes inside Kubernetes can be understood immediately.

For example, instead of only seeing:

```text
deployment.apps/kubescale-app scaled
```

the dashboard can visually show:

```text
2 Pods
   ↓
4 Pods
   ↓
6 Pods
   ↓
8 Pods
```

while also displaying the nodes on which those Pods are running.

This makes Kubernetes scaling and deployment behavior easier to understand and demonstrate.

---

# Future Improvements

Possible future extensions include:

- Real-time WebSocket-based dashboard updates
- CPU and memory charts over time
- Pod distribution visualization
- Deployment rollout timeline
- Replica history
- Network traffic visualization
- Request-per-second metrics
- Historical metrics storage
- Alerting
- Kubernetes event viewer
- Deployment controls from the dashboard
- Multi-namespace monitoring

---

# Author

**Harshit Chandra**

KubeScale Lab was developed as a practical Kubernetes and containerization project for learning and demonstrating DevOps concepts.

