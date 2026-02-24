import uuid
import logging
from typing import Dict, List, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pathlib import Path
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.api.middleware import LoggingMiddleware, SecurityMiddleware, RateLimitMiddleware
from backend.api.exceptions import AnalysisNotFoundError, VideoProcessingError
from backend.api.validators import (
    validate_video_file, validate_video_header, sanitize_filename, validate_analysis_id
)
from backend.config.settings import CORS_ORIGINS
from backend.api.models import VideoUploadResponse, AnalysisStatus
from backend.api.services.analysis import analysis_service
from backend.api.routers.analysis import router as analysis_router
from backend.api.routers.dna import router as dna_router
from backend.api.routers.simulator import router as simulator_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constants
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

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

@app.post("/analyze", response_model=VideoUploadResponse)
async def analyze_video(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...),
    analysis_id: Optional[str] = None
):
    """Upload video and start analysis"""
    # 1. Validate extension and size
    validate_video_file(video.filename, video.size)
    
    # 2. Validate content (magic numbers)
    validate_video_header(video.file)
    
    # 3. Sanitize filename
    sanitized_filename = sanitize_filename(video.filename)
    
    # Generate ID if needed
    if not analysis_id:
        analysis_id = str(uuid.uuid4())
    else:
        # Validate ID format
        validate_analysis_id(analysis_id)
    
    # Save file
    video_path = UPLOAD_DIR / f"{analysis_id}_{sanitized_filename}"
    try:
        with open(video_path, "wb") as buffer:
            content = await video.read()
            buffer.write(content)
    except Exception as e:
        logger.error(f"Failed to save uploaded video: {e}")
        raise HTTPException(status_code=500, detail="Failed to save video file")

    # Queue analysis
    await analysis_service.start_analysis(str(video_path), sanitized_filename, analysis_id)
    background_tasks.add_task(analysis_service.process_video, analysis_id, str(video_path))
    
    return VideoUploadResponse(
        analysis_id=analysis_id,
        message="Video uploaded successfully. Analysis started."
    )

@app.get("/analysis/{analysis_id}/status", response_model=AnalysisStatus)
async def get_analysis_status(analysis_id: str):
    """Get analysis status"""
    status_data = analysis_service.get_status(analysis_id)
    if not status_data:
        raise AnalysisNotFoundError(analysis_id)
    
    return AnalysisStatus(
        analysis_id=analysis_id,
        status=status_data.get("status", "unknown"),
        progress=status_data.get("progress", 0),
        current_frame=status_data.get("current_frame"),
        total_frames=status_data.get("total_frames")
    )

@app.get("/analysis/{analysis_id}")
async def get_analysis_result(analysis_id: str):
    """Get full analysis results (unified endpoint)"""
    results = analysis_service.get_results(analysis_id)
    if results is None: 
         # Could be not found OR not ready.
         # For simplicity, if status exists but no results -> 400 Not Ready
         status = analysis_service.get_status(analysis_id)
         if status:
             raise HTTPException(status_code=400, detail="Analysis not completed yet")
         raise AnalysisNotFoundError(analysis_id)
    
    # We return the raw results list for now to maintain some backward compat structure
    # ideally we return a wrapper object.
    return results

# Register routers
app.include_router(analysis_router)
app.include_router(dna_router)
app.include_router(simulator_router)


@app.get("/analyses")
async def list_analyses():
    """List all available analyses (memory only for now for simplicity)"""
    return {
        "analyses": analysis_service.list_analyses(),
        "total_count": len(analysis_service.list_analyses())
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
