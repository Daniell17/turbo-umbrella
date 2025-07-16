import uuid
import json
import asyncio
from pathlib import Path
from typing import Dict, List, Optional
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import cv2
import os

from src.detection.detector import YOLODetector
from src.tracking.tracker import PlayerTracker
from src.analysis.field_analyzer import FieldAnalyzer
from src.analysis.formation_analyzer import FormationAnalyzer
from src.analysis.tactical_events import TacticalEventDetector
from src.analysis.tactical_analyzer import TacticalAnalyzer
from api.models import (
    AnalysisResult, MatchSummary, VideoUploadResponse, 
    AnalysisStatus, TacticalEvent, Formation, Positioning, PlayerPosition
)

app = FastAPI(
    title="Football Tactical Analysis API",
    description="API for analyzing football match videos with tactical insights",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Storage for analysis results
UPLOAD_DIR = Path("uploads")
RESULTS_DIR = Path("results")
UPLOAD_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

# In-memory storage for analysis status and results
analysis_storage: Dict[str, Dict] = {}

class AnalysisProcessor:
    def __init__(self):
        self.detector = YOLODetector()
        self.tracker = PlayerTracker()
        self.field_analyzer = FieldAnalyzer()
        self.formation_analyzer = FormationAnalyzer()
        self.event_detector = TacticalEventDetector()
        self.tactical_analyzer = TacticalAnalyzer(
            self.field_analyzer, 
            self.formation_analyzer, 
            self.event_detector
        )

    async def process_video(self, analysis_id: str, video_path: str):
        """Process video and store results"""
        try:
            print(f"Starting analysis for {analysis_id}, video: {video_path}")
            analysis_storage[analysis_id]["status"] = "processing"
            analysis_storage[analysis_id]["progress"] = 0
            
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise Exception("Could not open video file")
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            analysis_storage[analysis_id]["total_frames"] = total_frames
            print(f"Video has {total_frames} frames")
            
            frame_count = 0
            tracking_initialized = False
            field_detected = False
            last_detection_frame = 0
            detection_interval = 45
            current_ball = None
            frame_skip = 3
            
            results = []
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                frame_count += 1
                
                # Skip frames for performance
                if frame_count % frame_skip != 0:
                    continue
                
                # Update progress
                progress = min(int((frame_count / total_frames) * 100), 99)
                analysis_storage[analysis_id]["progress"] = progress
                analysis_storage[analysis_id]["current_frame"] = frame_count
                
                if frame_count % 100 == 0:  # Log progress every 100 frames
                    print(f"Processing frame {frame_count}/{total_frames} ({progress}%)")
                
                run_detection = False
                
                # Field detection
                if frame_count % 180 == 0 or not field_detected:
                    try:
                        field_corners = self.field_analyzer.detect_field(frame)
                        if field_corners is not None:
                            field_detected = True
                            print(f"Field detected at frame {frame_count}")
                    except Exception as e:
                        print(f"Field detection error: {e}")
                
                # YOLO detection
                if frame_count - last_detection_frame >= detection_interval or not tracking_initialized:
                    try:
                        players, current_ball = self.detector.detect(frame)
                        run_detection = True
                        last_detection_frame = frame_count
                        if players:
                            self.tracker.init_trackers(frame, players)
                            tracking_initialized = True
                            print(f"Initialized tracking with {len(players)} players at frame {frame_count}")
                    except Exception as e:
                        print(f"Detection error at frame {frame_count}: {e}")
                
                # Update tracking
                try:
                    success, boxes = self.tracker.update(frame)
                except Exception as e:
                    print(f"Tracking error at frame {frame_count}: {e}")
                    success, boxes = False, []
                
                # Tactical analysis
                if frame_count % 15 == 0:
                    try:
                        player_positions = []
                        if success:
                            player_positions = [
                                (int(box[0] + box[2]/2), int(box[1] + box[3]/2)) 
                                for box in boxes
                            ]
                        
                        ball_position = None
                        if current_ball:
                            ball_position = (
                                int(current_ball[0] + current_ball[2]/2), 
                                int(current_ball[1] + current_ball[3]/2)
                            )
                        
                        analysis = self.tactical_analyzer.analyze_frame(
                            frame, player_positions, ball_position
                        )
                        
                        # Convert to API model
                        api_result = self._convert_to_api_model(analysis)
                        results.append(api_result)
                        
                        if len(results) % 10 == 0:  # Log every 10 analysis results
                            print(f"Generated {len(results)} analysis results")
                            
                    except Exception as e:
                        print(f"Tactical analysis error at frame {frame_count}: {e}")
            
            cap.release()
            print(f"Video processing completed. Generated {len(results)} analysis results")
            
            # Store final results
            analysis_storage[analysis_id]["status"] = "completed"
            analysis_storage[analysis_id]["progress"] = 100
            analysis_storage[analysis_id]["results"] = results
            
            try:
                analysis_storage[analysis_id]["summary"] = self.tactical_analyzer.get_match_summary()
                print("Match summary generated successfully")
            except Exception as e:
                print(f"Error generating summary: {e}")
                analysis_storage[analysis_id]["summary"] = {}
            
            # Save to file with advanced analysis
            results_file = RESULTS_DIR / f"{analysis_id}.json"
            
            # Collect advanced analysis data from recent results
            advanced_analysis_data = {}
            if results:
                recent_results = results[-5:]  # Last 5 analysis points
                
                # Extract advanced analysis from the most recent result
                for result in recent_results:
                    if hasattr(result, 'dict'):
                        result_dict = result.dict()
                    else:
                        result_dict = result
                    
                    # If advanced analysis was included in tactical analysis
                    if 'advanced_analysis' in str(result_dict):
                        # This would be populated by the enhanced tactical analyzer
                        advanced_analysis_data = getattr(result, 'advanced_analysis', {})
                        break
            
            try:
                with open(results_file, 'w') as f:
                    json.dump({
                        "analysis_id": analysis_id,
                        "results": [r.dict() if hasattr(r, 'dict') else r for r in results],
                        "summary": analysis_storage[analysis_id]["summary"],
                        "advanced_analysis": advanced_analysis_data,
                        "metadata": {
                            "total_frames": total_frames,
                            "processed_frames": frame_count,
                            "filename": analysis_storage[analysis_id]["filename"]
                        }
                    }, f, indent=2)
                print(f"Results saved to {results_file}")
            except Exception as e:
                print(f"Error saving results: {e}")
                
        except Exception as e:
            print(f"Critical error in video processing: {e}")
            analysis_storage[analysis_id]["status"] = "failed"
            analysis_storage[analysis_id]["error"] = str(e)
    
    def _convert_to_api_model(self, analysis: dict) -> AnalysisResult:
        """Convert internal analysis format to API model"""
        # Convert formations
        formations = None
        if analysis.get('formations'):
            formations = Formation(
                team1=analysis['formations'].get('team1', 'unknown'),
                team2=analysis['formations'].get('team2', 'unknown')
            )
        
        # Convert events
        events = []
        for event in analysis.get('events', []):
            api_event = TacticalEvent(
                type=event['type'],
                timestamp=event.get('timestamp', 0)
            )
            
            if 'position' in event:
                api_event.position = PlayerPosition(x=event['position'][0], y=event['position'][1])
            if 'team' in event:
                api_event.team = event['team']
            if 'intensity' in event:
                api_event.intensity = event['intensity']
            if 'phase' in event:
                api_event.phase = event['phase']
            if 'movement' in event:
                api_event.movement = event['movement']
                
            events.append(api_event)
        
        # Convert positioning
        positioning = None
        if analysis.get('positioning'):
            pos_data = analysis['positioning']
            positioning = Positioning(
                compactness=pos_data['compactness'],
                width=pos_data['width'],
                depth=pos_data['depth'],
                ball_attraction=pos_data['ball_attraction']
            )
        
        result = AnalysisResult(
            timestamp=analysis['timestamp'],
            formations=formations,
            events=events,
            positioning=positioning,
            tactical_insights=analysis.get('tactical_insights', [])
        )
        
        # Add advanced analysis data if available
        if 'advanced_analysis' in analysis:
            result.advanced_analysis = analysis['advanced_analysis']
        
        return result

# Initialize processor
processor = AnalysisProcessor()

@app.post("/analyze-video", response_model=VideoUploadResponse)
async def upload_and_analyze_video(
    background_tasks: BackgroundTasks,
    video: UploadFile = File(...)
):
    """Upload video and start analysis"""
    print(f"Received file: {video.filename}, content_type: {video.content_type}")
    
    # More flexible content type checking
    if not (video.content_type and 
            (video.content_type.startswith('video/') or 
             video.filename.lower().endswith(('.mp4', '.avi', '.mov', '.mkv', '.wmv')))):
        raise HTTPException(status_code=400, detail="File must be a video")
    
    # Generate unique analysis ID
    analysis_id = str(uuid.uuid4())
    
    # Save uploaded file
    video_path = UPLOAD_DIR / f"{analysis_id}_{video.filename}"
    with open(video_path, "wb") as buffer:
        content = await video.read()
        buffer.write(content)
    
    print(f"Video saved to: {video_path}")
    
    # Initialize analysis storage
    analysis_storage[analysis_id] = {
        "status": "queued",
        "progress": 0,
        "video_path": str(video_path),
        "filename": video.filename
    }
    
    # Start background processing
    background_tasks.add_task(processor.process_video, analysis_id, str(video_path))
    
    return VideoUploadResponse(
        analysis_id=analysis_id,
        message="Video uploaded successfully. Analysis started."
    )

@app.get("/analysis/{analysis_id}/status", response_model=AnalysisStatus)
async def get_analysis_status(analysis_id: str):
    """Get analysis status"""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    data = analysis_storage[analysis_id]
    return AnalysisStatus(
        analysis_id=analysis_id,
        status=data["status"],
        progress=data["progress"],
        current_frame=data.get("current_frame"),
        total_frames=data.get("total_frames")
    )

@app.get("/analysis/{analysis_id}/results", response_model=List[AnalysisResult])
async def get_analysis_results(analysis_id: str):
    """Get analysis results"""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    data = analysis_storage[analysis_id]
    if data["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed yet")
    
    return data.get("results", [])

@app.get("/analysis/{analysis_id}/summary", response_model=MatchSummary)
async def get_match_summary(analysis_id: str):
    """Get match summary"""
    if analysis_id not in analysis_storage:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    data = analysis_storage[analysis_id]
    if data["status"] != "completed":
        raise HTTPException(status_code=400, detail="Analysis not completed yet")
    
    summary = data.get("summary", {})
    return MatchSummary(**summary)

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "Football Analysis API is running"}

# Import advanced routes
try:
    from api.advanced_routes import router as advanced_router
    app.include_router(advanced_router)
    advanced_routes_available = True
except ImportError:
    advanced_routes_available = False

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
