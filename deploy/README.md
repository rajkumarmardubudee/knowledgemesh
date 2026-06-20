# KnowledgeMesh Deployment

This directory contains production-oriented deployment assets for Docker Compose, raw Kubernetes, and Helm.

## Build Images

Backend:

```powershell
docker build -t ghcr.io/example/knowledgemesh-api:0.1.0 -f Dockerfile .
```

Frontend:

```powershell
docker build -t ghcr.io/example/knowledgemesh-web:0.1.0 `
  -f apps/web/Dockerfile `
  --build-arg NEXT_PUBLIC_KM_API_BASE_URL=https://api.knowledgemesh.example.com `
  --build-arg NEXT_PUBLIC_KM_APP_NAME=KnowledgeMesh `
  --build-arg NEXT_PUBLIC_KM_AUTH_ENABLED=false `
  .
```

`NEXT_PUBLIC_*` values are compiled into the Next.js bundle. Build one web image per public environment configuration, or introduce a runtime config endpoint before reusing a single image across environments.

## Docker Compose

Create `.env` from `.env.example`, replace secrets, then run:

```powershell
docker compose up -d --build
```

The Compose stack includes API, web, Elasticsearch with persistent storage, Prometheus, Grafana, Tempo, and the OpenTelemetry Collector.

## Raw Kubernetes

Create a real secret from `deploy/kubernetes/secret.example.yaml`, update hosts and image names, then apply:

```powershell
kubectl apply -f deploy/kubernetes/namespace.yaml
kubectl apply -f deploy/kubernetes/secret.yaml
kubectl apply -f deploy/kubernetes/
```

## Helm

Use the chart when you need repeatable environment-specific releases:

```powershell
helm upgrade --install knowledgemesh deploy/helm/knowledgemesh `
  --namespace knowledgemesh `
  --create-namespace `
  -f deploy/helm/knowledgemesh/values.yaml `
  -f values.prod.yaml
```

Override image repositories, tags, hosts, TLS secret, storage class, and secret values for each environment.
