"""
FastAPI middleware for logging HTTP requests and responses.
Includes request ID tracking for debugging and correlation.
"""

import logging
import time
import uuid
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from core.logging_config import get_logger

logger = get_logger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log all HTTP requests and responses.
    
    Features:
    - Assigns unique request ID to each request
    - Logs request details (method, path, client)
    - Logs response details (status code, duration)
    - Adds request ID to response headers for tracing
    """
    
    def __init__(
        self,
        app: ASGIApp,
        log_request_body: bool = False,
        log_response_body: bool = False,
        exclude_paths: list[str] | None = None
    ):
        """
        Initialize the middleware.
        
        Args:
            app: ASGI application
            log_request_body: Whether to log request bodies (be careful with sensitive data)
            log_response_body: Whether to log response bodies
            exclude_paths: Paths to exclude from logging (e.g., ["/health", "/metrics"])
        """
        super().__init__(app)
        self.log_request_body = log_request_body
        self.log_response_body = log_response_body
        self.exclude_paths = exclude_paths or []
    
    async def dispatch(
        self,
        request: Request,
        call_next: Callable
    ) -> Response:
        """
        Process the request and log details.
        
        Args:
            request: Incoming HTTP request
            call_next: Next middleware/route handler
        
        Returns:
            HTTP response
        """
        # Generate unique request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Skip logging for excluded paths
        if request.url.path in self.exclude_paths:
            return await call_next(request)
        
        # Extract request details
        client_host = request.client.host if request.client else "unknown"
        method = request.method
        path = request.url.path
        query_params = str(request.query_params) if request.query_params else ""
        
        # Log request
        logger.info(
            f"Request started: {method} {path}",
            extra={
                "request_id": request_id,
                "method": method,
                "path": path,
                "query_params": query_params,
                "client_ip": client_host,
                "user_agent": request.headers.get("user-agent", "unknown")
            }
        )
        
        # Optionally log request body (be careful with sensitive data!)
        if self.log_request_body and method in ["POST", "PUT", "PATCH"]:
            try:
                body = await request.body()
                if body:
                    # Limit body size in logs
                    body_str = body.decode("utf-8")[:1000]
                    logger.debug(
                        f"Request body: {body_str}",
                        extra={"request_id": request_id}
                    )
            except Exception as e:
                logger.warning(
                    f"Failed to read request body: {e}",
                    extra={"request_id": request_id}
                )
        
        # Process request and measure time
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Add request ID to response headers
            response.headers["X-Request-ID"] = request_id
            
            # Log response
            logger.info(
                f"Request completed: {method} {path} - {response.status_code} - {duration_ms}ms",
                extra={
                    "request_id": request_id,
                    "method": method,
                    "path": path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms
                }
            )
            
            return response
            
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            
            # Log error
            logger.error(
                f"Request failed: {method} {path} - {duration_ms}ms",
                extra={
                    "request_id": request_id,
                    "method": method,
                    "path": path,
                    "duration_ms": duration_ms,
                    "error": str(e)
                },
                exc_info=True
            )
            
            raise


class RequestContextLogger(logging.LoggerAdapter):
    """
    Logger adapter that automatically adds request context to log records.
    Use this in route handlers to include request ID in all logs.
    """
    
    def process(self, msg, kwargs):
        """Add request context to log record."""
        extra = kwargs.get("extra", {})
        
        # Add request ID if available
        if hasattr(self.extra, "request_id"):
            extra["request_id"] = self.extra.request_id
        
        kwargs["extra"] = extra
        return msg, kwargs


def get_request_logger(request: Request) -> RequestContextLogger:
    """
    Get a logger that includes request context.
    
    Usage in route handlers:
        logger = get_request_logger(request)
        logger.info("Processing user request")
        # Output: ... | request_id=abc-123 | Processing user request
    
    Args:
        request: FastAPI request object
    
    Returns:
        Logger with request context
    """
    base_logger = get_logger(__name__)
    request_id = getattr(request.state, "request_id", "unknown")
    
    return RequestContextLogger(
        base_logger,
        {"request_id": request_id}
    )