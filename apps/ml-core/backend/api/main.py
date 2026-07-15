import logging
import json
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pathlib import Path
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.api.middleware import LoggingMiddleware, SecurityMiddleware, RateLimitMiddleware, ServiceTokenMiddleware
from backend.config.settings import CORS_ORIGINS, ML_SERVICE_TOKEN
from backend.api.services.analysis import analysis_service
from backend.api.routers.analysis import router as analysis_router
from backend.api.routers.dna import router as dna_router
from backend.api.routers.simulator import router as simulator_router
from backend.api.routers.archive import router as archive_router
from backend.api.routers.export import router as export_router
from backend.api.routers.predictions import router as predictions_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def _read_service_version() -> str:
    try:
        package_json = Path(__file__).resolve().parents[2] / "package.json"
        with package_json.open(encoding="utf-8") as handle:
            return json.load(handle).get("version", "1.0.0")
    except Exception:
        return "1.0.0"

app = FastAPI(
    title="Football Tactical Analysis API",
    description="API for analyzing football match videos with tactical insights",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Middleware (order matters: last added = first executed)
app.add_middleware(LoggingMiddleware)
app.add_middleware(SecurityMiddleware)
app.add_middleware(RateLimitMiddleware, max_requests=100, window_seconds=60)
app.add_middleware(ServiceTokenMiddleware, service_token=ML_SERVICE_TOKEN)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception Handlers
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    logger.error(f"HTTP Exception: {exc.status_code} - {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "status_code": exc.status_code}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    logger.error(f"Validation Error: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors(), "status_code": 422}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.error(f"Unhandled Exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected error occurred. Please contact support.",
            "details": str(exc) if app.debug else None
        }
    )

from backend.api.exceptions import BaseAPIException

@app.exception_handler(BaseAPIException)
async def api_exception_handler(request, exc: BaseAPIException):
    logger.error(f"API Exception: {exc.code} - {exc.message}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code": exc.code,
            "message": exc.message,
            "details": exc.details
        }
    )

# --- Endpoints ---

@app.get("/health")
async def health_check():
    """Health check endpoint with detailed status"""
    version = _read_service_version()
    analysis_status = {
        "available": analysis_service.modules_available,
        "degraded": not analysis_service.modules_available,
        "modules": {
            "detector": getattr(analysis_service, "detector", None) is not None,
            "tracker": getattr(analysis_service, "tracker", None) is not None,
            "field_analyzer": getattr(analysis_service, "field_analyzer", None) is not None,
            "formation_analyzer": getattr(analysis_service, "formation_analyzer", None) is not None,
            "event_detector": getattr(analysis_service, "event_detector", None) is not None,
            "tactical_analyzer": getattr(analysis_service, "tactical_analyzer", None) is not None,
        },
    }
    modules_available = {
        "analysis": analysis_service.modules_available,
        "simulator": True,
        "dna": True,
        "archive": True,
        "export": True,
        "predictions": True,
    }
    degraded_mode = not analysis_service.modules_available
    overall_status = "healthy" if analysis_service.modules_available else "degraded"
    return {
        "status": overall_status,
        "version": version,
        "message": "Football Analysis API is running",
        "analysis": analysis_status,
        "analysis_modules_available": analysis_service.modules_available,
        "degraded_mode": degraded_mode,
        "modules_available": modules_available,
    }

# Register routers
app.include_router(analysis_router)
app.include_router(dna_router)
app.include_router(simulator_router)
app.include_router(archive_router)
app.include_router(export_router)
app.include_router(predictions_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
