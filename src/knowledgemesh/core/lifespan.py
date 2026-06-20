import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger = logging.getLogger("knowledgemesh")
    app.state.logger = logger

    logger.info(
        "Application startup",
        extra={
            "event": "app_startup",
            "app_name": app.state.settings.app_name,
            "version": app.state.settings.app_version,
            "environment": app.state.settings.environment,
        },
    )

    try:
        yield
    finally:
        await app.state.container.close()

        logger.info(
            "Application shutdown",
            extra={
                "event": "app_shutdown",
                "app_name": app.state.settings.app_name,
                "version": app.state.settings.app_version,
            },
        )
