# KnowledgeMesh Observability

This stack runs Prometheus, Grafana, Tempo, and an OpenTelemetry Collector for the FastAPI backend.

Start the stack:

```powershell
docker compose -f observability/docker-compose.yml up -d
```

Run the API with tracing export enabled:

```powershell
$env:KM_OTEL_EXPORTER_OTLP_ENDPOINT = "http://localhost:4317"
$env:KM_OTEL_EXPORTER_OTLP_INSECURE = "true"
.venv\Scripts\python.exe -m uvicorn knowledgemesh.main:app --reload
```

Endpoints:

- API metrics: `http://localhost:8000/metrics`
- Health: `http://localhost:8000/api/v1/health`
- Readiness: `http://localhost:8000/api/v1/health/ready`
- Prometheus: `http://localhost:9090`
- Grafana: `http://localhost:3001` with `admin` / `admin`
