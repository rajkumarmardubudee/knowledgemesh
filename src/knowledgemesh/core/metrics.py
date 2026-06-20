from dataclasses import dataclass
from time import perf_counter

from fastapi import FastAPI, Request, Response
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, generate_latest
from prometheus_client.gc_collector import GCCollector
from prometheus_client.platform_collector import PlatformCollector
from prometheus_client.process_collector import ProcessCollector

from knowledgemesh.core.config import Settings


@dataclass(slots=True)
class HttpMetrics:
    requests_total: Counter
    request_duration_seconds: Histogram
    requests_in_progress: Gauge


def configure_metrics(app: FastAPI, settings: Settings) -> None:
    if not settings.metrics_enabled:
        return

    registry = CollectorRegistry(auto_describe=True)
    _register_default_collectors(registry)

    app.state.metrics_registry = registry
    app.state.http_metrics = HttpMetrics(
        requests_total=Counter(
            "km_http_requests_total",
            "Total HTTP requests handled by KnowledgeMesh.",
            ["method", "route", "status_code"],
            registry=registry,
        ),
        request_duration_seconds=Histogram(
            "km_http_request_duration_seconds",
            "HTTP request latency in seconds.",
            ["method", "route", "status_code"],
            buckets=settings.metrics_http_duration_buckets,
            registry=registry,
        ),
        requests_in_progress=Gauge(
            "km_http_requests_in_progress",
            "HTTP requests currently being handled.",
            ["method", "route"],
            registry=registry,
        ),
    )

    @app.get(settings.metrics_path, include_in_schema=False)
    async def metrics_endpoint() -> Response:
        return Response(
            content=generate_latest(registry),
            media_type="text/plain; version=0.0.4; charset=utf-8",
        )


def observe_http_request(request: Request, status_code: int, started_at: float) -> None:
    metrics: HttpMetrics | None = getattr(request.app.state, "http_metrics", None)
    if metrics is None:
        return

    route = _route_template(request)
    method = request.method
    status = str(status_code)
    duration = perf_counter() - started_at

    metrics.requests_total.labels(method=method, route=route, status_code=status).inc()
    metrics.request_duration_seconds.labels(
        method=method,
        route=route,
        status_code=status,
    ).observe(duration)


def track_in_progress(request: Request) -> Gauge:
    metrics: HttpMetrics = request.app.state.http_metrics
    return metrics.requests_in_progress.labels(
        method=request.method,
        route=_route_template(request),
    )


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path or request.url.path


def _register_default_collectors(registry: CollectorRegistry) -> None:
    ProcessCollector(registry=registry)
    PlatformCollector(registry=registry)
    GCCollector(registry=registry)
