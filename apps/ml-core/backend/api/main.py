import logging
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pathlib import Path
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.api.middleware import LoggingMiddleware, SecurityMiddleware, RateLimitMiddleware
from backend.config.settings import CORS_ORIGINS
from backend.api.services.analysis import analysis_service
from backend.api.routers.analysis import router as analysis_router
from backend.api.routers.dna import router as dna_router
from backend.api.routers.simulator import router as simulator_router
from backend.api.routers.archive import router as archive_router
from backend.api.routers.export import router as export_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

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

# Events
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    try:
        from backend.database.database import init_database
        init_database()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        logger.warning("Continuing without database connection")

# --- Endpoints ---

@app.get("/health")
async def health_check():
    """Health check endpoint with detailed status"""
    from backend.database.database import db_manager
    db_status = "connected"
    try:
        if db_manager.engine:
            db_manager.engine.connect()
    except Exception:
        db_status = "disconnected"
    
    return {
        "status": "healthy",
        "message": "Football Analysis API is running",
        "database": db_status,
        "analysis_modules_available": analysis_service.modules_available
    }

# Register routers
app.include_router(analysis_router)
app.include_router(dna_router)
app.include_router(simulator_router)
app.include_router(archive_router)
app.include_router(export_router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
