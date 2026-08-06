"""
Middleware for request processing, security, and logging
"""
import os
import time
import logging
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from typing import Callable

logger = logging.getLogger(__name__)

class LoggingMiddleware(BaseHTTPMiddleware):
    """Log all HTTP requests with timing information"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        logger.info(
            f"Request: {request.method} {request.url.path} - "
            f"Client: {request.client.host if request.client else 'unknown'}"
        )
        
        try:
            response = await call_next(request)
            process_time = time.time() - start_time
            
            logger.info(
                f"Response: {request.method} {request.url.path} - "
                f"Status: {response.status_code} - "
                f"Time: {process_time:.3f}s"
            )
            
            response.headers["X-Process-Time"] = str(process_time)
            return response
        except Exception as e:
            process_time = time.time() - start_time
            logger.error(
                f"Error: {request.method} {request.url.path} - "
                f"Time: {process_time:.3f}s - "
                f"Error: {str(e)}"
            )
            raise

class SecurityMiddleware(BaseHTTPMiddleware):
    """Add security headers to responses"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple rate limiting middleware"""
    
    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = {}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        client_ip = request.client.host if request.client else "unknown"
        current_time = time.time()
        
        if client_ip not in self.requests:
            self.requests[client_ip] = []
        
        request_times = self.requests[client_ip]
        request_times[:] = [t for t in request_times if current_time - t < self.window_seconds]
        
        if len(request_times) >= self.max_requests:
            logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Please try again later."}
            )
        
        request_times.append(current_time)
        return await call_next(request)


class ServiceTokenMiddleware(BaseHTTPMiddleware):
    """Require X-ML-Service-Token / Bearer for ML endpoints.

    In production (NODE_ENV=production), a token is always required.
    In non-production, requests are allowed without a token only when
    ML_SERVICE_TOKEN is unset (local development convenience).
    """

    OPEN_PATHS = {"/health", "/docs", "/redoc", "/openapi.json"}

    def __init__(self, app, service_token: str = ""):
        super().__init__(app)
        self.service_token = (service_token or "").strip()
        self.require_token = (
            os.environ.get("NODE_ENV", "").lower() == "production"
            or bool(self.service_token)
        )

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        if path in self.OPEN_PATHS or path.startswith("/docs") or path.startswith("/redoc"):
            return await call_next(request)

        if not self.require_token:
            return await call_next(request)

        if not self.service_token:
            logger.error("ML_SERVICE_TOKEN is required in production but is not set")
            return JSONResponse(
                status_code=503,
                content={"detail": "ML service token is not configured"},
            )

        header_token = request.headers.get("x-ml-service-token", "")
        auth = request.headers.get("authorization", "")
        bearer = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
        provided = header_token or bearer

        if provided != self.service_token:
            logger.warning("Rejected ML request without valid service token: %s", path)
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid or missing ML service token"},
            )

        return await call_next(request)

