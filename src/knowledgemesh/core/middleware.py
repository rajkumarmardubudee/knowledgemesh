import logging
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from knowledgemesh.core.exceptions import ApiError, error_response
from knowledgemesh.core.metrics import observe_http_request, track_in_progress


RequestHandler = Callable[[Request], Awaitable[Response]]


def register_middleware(app: FastAPI) -> None:
    settings = app.state.settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[str(origin) for origin in settings.allowed_origins],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", settings.request_id_header],
        expose_headers=[settings.request_id_header, settings.correlation_id_header],
    )

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)

    @app.middleware("http")
    async def request_context_middleware(request: Request, call_next: RequestHandler) -> Response:
        request_id = request.headers.get(settings.request_id_header) or str(uuid.uuid4())
        correlation_id = request.headers.get(settings.correlation_id_header) or request_id

        request.state.request_id = request_id
        request.state.correlation_id = correlation_id
        _set_current_span_context(request_id=request_id, correlation_id=correlation_id)

        response = await call_next(request)
        response.headers[settings.request_id_header] = request_id
        response.headers[settings.correlation_id_header] = correlation_id
        return response

    @app.middleware("http")
    async def authentication_middleware(request: Request, call_next: RequestHandler) -> Response:
        if request.method == "OPTIONS" or _is_public_path(request.url.path, settings.auth_public_paths):
            return await call_next(request)

        authorization = request.headers.get("authorization", "")
        token = _bearer_token(authorization)

        if not token:
            if settings.auth_enabled:
                return error_response(
                    request=request,
                    status_code=401,
                    code="authentication_required",
                    message="Bearer token is required.",
                )
            return await call_next(request)

        try:
            result = await request.app.state.container.auth_service.validate_bearer_token(token)
        except ApiError as exc:
            if settings.auth_enabled:
                return error_response(
                    request=request,
                    status_code=exc.status_code,
                    code=exc.code,
                    message=exc.message,
                    details=exc.details,
                )
            return await call_next(request)

        request.state.user = result.user
        request.state.auth_claims = result.claims
        return await call_next(request)

    @app.middleware("http")
    async def access_log_middleware(request: Request, call_next: RequestHandler) -> Response:
        logger = logging.getLogger("knowledgemesh.access")
        started = time.perf_counter()
        in_progress = track_in_progress(request) if settings.metrics_enabled else None

        if in_progress is not None:
            in_progress.inc()

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = round((time.perf_counter() - started) * 1000, 2)
            observe_http_request(request, status_code=500, started_at=started)
            logger.exception(
                "HTTP request failed",
                extra=_access_log_extra(request, status_code=500, duration_ms=duration_ms),
            )
            raise
        finally:
            if in_progress is not None:
                in_progress.dec()

        duration_ms = round((time.perf_counter() - started) * 1000, 2)
        observe_http_request(request, status_code=response.status_code, started_at=started)

        logger.info(
            "HTTP request completed",
            extra=_access_log_extra(
                request,
                status_code=response.status_code,
                duration_ms=duration_ms,
            ),
        )
        return response

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next: RequestHandler) -> Response:
        response = await call_next(request)
        response.headers["x-content-type-options"] = "nosniff"
        response.headers["x-frame-options"] = "DENY"
        response.headers["referrer-policy"] = "no-referrer"
        response.headers["permissions-policy"] = "camera=(), microphone=(), geolocation=()"
        return response


def _bearer_token(authorization: str) -> str | None:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    return token.strip()


def _is_public_path(path: str, public_paths: list[str]) -> bool:
    return any(path == public_path or path.startswith(f"{public_path}/") for public_path in public_paths)


def _access_log_extra(request: Request, *, status_code: int, duration_ms: float) -> dict[str, object]:
    return {
        "event": "http_request",
        "method": request.method,
        "path": request.url.path,
        "route": _route_template(request),
        "status_code": status_code,
        "duration_ms": duration_ms,
        "request_id": getattr(request.state, "request_id", None),
        "correlation_id": getattr(request.state, "correlation_id", None),
    }


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path or request.url.path


def _set_current_span_context(*, request_id: str, correlation_id: str) -> None:
    try:
        from opentelemetry import trace
    except ImportError:
        return

    span = trace.get_current_span()
    if not span.is_recording():
        return

    span.set_attribute("http.request_id", request_id)
    span.set_attribute("http.correlation_id", correlation_id)
