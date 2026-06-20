from fastapi import FastAPI

from knowledgemesh.api.router import api_router
from knowledgemesh.core.config import Settings, get_settings
from knowledgemesh.core.container import Container
from knowledgemesh.core.exceptions import register_exception_handlers
from knowledgemesh.core.lifespan import lifespan
from knowledgemesh.core.logging import configure_logging
from knowledgemesh.core.middleware import register_middleware
from knowledgemesh.core.metrics import configure_metrics
from knowledgemesh.core.telemetry import configure_telemetry


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings)

    app = FastAPI(
        title=resolved_settings.app_name,
        description="KnowledgeMesh enterprise AI platform API.",
        version=resolved_settings.app_version,
        docs_url=resolved_settings.docs_url,
        redoc_url=resolved_settings.redoc_url,
        openapi_url=resolved_settings.openapi_url,
        lifespan=lifespan,
    )

    app.state.settings = resolved_settings
    app.state.container = Container(settings=resolved_settings)

    register_exception_handlers(app)
    register_middleware(app)
    configure_metrics(app, resolved_settings)
    app.include_router(api_router)
    configure_telemetry(app, resolved_settings)

    return app


app = create_app()
