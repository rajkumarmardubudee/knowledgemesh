import asyncio
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Response, status
from pydantic import BaseModel, Field

from knowledgemesh.core.dependencies import ContainerDep, SettingsDep
from knowledgemesh.core.exceptions import ApiError


router = APIRouter()


class HealthCheck(BaseModel):
    name: str
    status: Literal["ok", "degraded"]
    duration_ms: float
    code: str | None = None
    message: str | None = None


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    checked_at: datetime = Field(default_factory=lambda: datetime.now(tz=UTC))
    checks: list[HealthCheck] = Field(default_factory=list)


@router.get("/health", response_model=HealthResponse)
async def health(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get("/health/live", response_model=HealthResponse)
async def liveness(settings: SettingsDep) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get("/health/ready", response_model=HealthResponse)
async def readiness(
    settings: SettingsDep,
    container: ContainerDep,
    response: Response,
) -> HealthResponse:
    checks: list[HealthCheck] = []

    for readiness_check in container.readiness_checks():
        started_at = datetime.now(tz=UTC)
        name = readiness_check.__class__.__name__

        try:
            await asyncio.wait_for(
                readiness_check.check(),
                timeout=settings.readiness_timeout_seconds,
            )
        except Exception as exc:
            checks.append(
                HealthCheck(
                    name=name,
                    status="degraded",
                    duration_ms=_duration_ms(started_at),
                    code=_error_code(exc),
                    message=str(_error_message(exc)),
                )
            )
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return HealthResponse(
                status="degraded",
                service=settings.app_name,
                version=settings.app_version,
                environment=settings.environment,
                checks=checks,
            )

        checks.append(
            HealthCheck(
                name=name,
                status="ok",
                duration_ms=_duration_ms(started_at),
            )
        )

    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        checks=checks,
    )


def _duration_ms(started_at: datetime) -> float:
    return round((datetime.now(tz=UTC) - started_at).total_seconds() * 1000, 2)


def _error_code(exc: Exception) -> str:
    if isinstance(exc, TimeoutError):
        return "readiness_timeout"
    if isinstance(exc, ApiError):
        return exc.code
    return exc.__class__.__name__


def _error_message(exc: Exception) -> str:
    if isinstance(exc, TimeoutError):
        return "Readiness check timed out."
    if isinstance(exc, ApiError):
        return exc.message
    return str(exc)
