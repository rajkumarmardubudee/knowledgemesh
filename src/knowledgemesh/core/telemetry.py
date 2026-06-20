import logging

from fastapi import FastAPI

from knowledgemesh.core.config import Settings


def configure_telemetry(app: FastAPI, settings: Settings) -> None:
    if not settings.telemetry_enabled:
        return

    logger = logging.getLogger("knowledgemesh.telemetry")

    try:
        from opentelemetry import trace
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
    except ImportError:
        logger.warning(
            "OpenTelemetry packages are not installed; telemetry instrumentation is disabled",
            extra={"event": "otel_disabled"},
        )
        return

    current_provider = trace.get_tracer_provider()
    if current_provider.__class__.__name__ != "ProxyTracerProvider":
        FastAPIInstrumentor.instrument_app(app, tracer_provider=current_provider)
        _instrument_httpx(HTTPXClientInstrumentor, logger)
        return

    resource = Resource.create(
        {
            "service.name": settings.otel_service_name,
            "service.version": settings.app_version,
            "deployment.environment": settings.environment,
        }
    )

    provider = TracerProvider(resource=resource)

    if settings.otel_console_exporter_enabled:
        provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))

    if settings.otel_exporter_otlp_endpoint:
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

            provider.add_span_processor(
                BatchSpanProcessor(
                    OTLPSpanExporter(
                        endpoint=settings.otel_exporter_otlp_endpoint,
                        insecure=settings.otel_exporter_otlp_insecure,
                    )
                )
            )
        except ImportError:
            logger.warning(
                "OTLP exporter package is not installed; OTLP export is disabled",
                extra={"event": "otel_otlp_disabled"},
            )

    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app, tracer_provider=provider)
    _instrument_httpx(HTTPXClientInstrumentor, logger)


def _instrument_httpx(instrumentor_class: type, logger: logging.Logger) -> None:
    try:
        instrumentor_class().instrument()
    except Exception:
        logger.exception(
            "Failed to instrument HTTPX clients",
            extra={"event": "otel_httpx_instrumentation_failed"},
        )
