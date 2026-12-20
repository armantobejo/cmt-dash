"""Logging middleware — log method, path, client, status, duration."""

import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - start) * 1000
        print(
            f"{request.method} {request.url.path} "
            f"client={request.client.host if request.client else 'unknown'} "
            f"status={response.status_code} duration_ms={duration_ms:.1f}"
        )
        return response
