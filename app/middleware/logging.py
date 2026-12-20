"""ASGI middleware that logs HTTP requests."""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
import time
import logging


class RequestLogMiddleware(BaseHTTPMiddleware):
    """Logging middleware for HTTP requests."""

    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        process_time = time.time() - start_time
        
        # Log request info
        logging.getLogger("cmt.access").info(
            f"{request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s"
        )
        
        return response