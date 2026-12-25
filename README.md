# Flask Prometheus Demo App on DigitalOcean Kubernetes (DOKS)

A lightweight Python Flask REST API instrumented with `prometheus_client` to expose RED (Rate, Errors, Duration) and in-flight concurrency metrics, containerized with Gunicorn, and deployed onto a DigitalOcean Kubernetes (`DOKS`) cluster with Prometheus and Grafana observability.

## Architecture Overview

![Architecture Diagram](./assets/architecture.jpg)

### Infrastructure & Kubernetes Components

* **Cloud Provider & Region:** DigitalOcean (`blr1`)
* **Kubernetes Cluster:** `load-demo` (`DOKS`)
* **Container Registry:** DigitalOcean Container Registry (`registry.digitalocean.com/backendapis/load-api:v1`) authenticated via `imagePullSecrets` (`registry-backendapis`)
* **External Traffic Entry:** DigitalOcean Load Balancer (`129.212.244.221:80`) forwarding traffic to the Kubernetes `LoadBalancer` Service (`load-api`) on target port `5000`
* **Application Workload (`namespace: demo`):**
  * **Deployment:** `load-api` running `2` replicas
  * **Runtime:** Python 3.12 + Gunicorn (`0.0.0.0:5000`, `1` worker, `4` threads)
* **Observability Stack (`namespace: monitoring`):**
  * **Prometheus Server:** Scrapes `/metrics` on port `5000` across application pods
  * **Grafana Dashboards:** Visualizes request rates, latency percentiles, error counts, and in-flight concurrency

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Health check returning status (`"ok"`) and the serving pod hostname. Used by Kubernetes readiness and liveness probes. |
| `GET` | `/load?ms=200` | Simulates CPU-bound SHA-256 hashing load for `ms` milliseconds (clamped between `1` and `2000` ms) to test latency and scaling. |
| `GET` | `/metrics` | Exposes application metrics in standard Prometheus text exposition format. |

---

## Exposed Prometheus Metrics

| Metric Name | Type | Labels | Description |
| :--- | :--- | :--- | :--- |
| `http_requests_total` | `Counter` | `method`, `endpoint`, `status` | Total count of processed HTTP requests. |
| `http_request_duration_seconds` | `Histogram` | `endpoint` | Distribution of HTTP request durations across latency buckets (`5ms` to `10s`). |
| `http_requests_in_flight` | `Gauge` | — | Number of active HTTP requests currently being handled. |

---

## Grafana Dashboard Preview

![Grafana Dashboard Preview](./assets/grafana-dashboard.jpg)

---

## Quick Start & Deployment

### 1. Build and Push the Container Image

Build the image for `linux/amd64` and push it to DigitalOcean Container Registry:

```bash
doctl registry login
docker build --platform linux/amd64 -t registry.digitalocean.com/backendapis/load-api:v1 .
docker push registry.digitalocean.com/backendapis/load-api:v1
```

### 2. Configure Cluster Access & Registry Secret

Connect `kubectl` to your DOKS cluster, create the `demo` namespace, and configure the DOCR pull secret:

```bash
doctl kubernetes cluster kubeconfig save load-demo
kubectl create namespace demo
doctl registry kubernetes-manifest --namespace demo | kubectl apply -f -
kubectl patch serviceaccount default -n demo -p '{"imagePullSecrets": [{"name": "registry-backendapis"}]}'
```

### 3. Deploy the Application & Service

Apply your Kubernetes Deployment and LoadBalancer Service manifests:

```bash
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
```

Verify that both pods are running and check the external LoadBalancer IP:

```bash
kubectl get pods -n demo
kubectl get svc -n demo
```

### 4. Verify Endpoints & Generate Load

Test the health, CPU load, and Prometheus metrics endpoints via the external IP:

```bash
export LB_IP=\$(kubectl get svc load-api -n demo -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

# Check health
curl http://\$LB_IP/health

# Simulate 500ms of CPU load
curl "http://\$LB_IP/load?ms=500"

# Inspect raw Prometheus metrics
curl http://\$LB_IP/metrics
```
