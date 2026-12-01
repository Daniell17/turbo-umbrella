import logging
import math
import uuid
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import cv2
import numpy as np

from backend.api.models import (
    AnalysisResult, MatchSummary, VideoUploadResponse, 
    AnalysisStatus, TacticalEvent, Formation, Positioning, PlayerPosition
)
from backend.api.utils import load_analysis_results, get_all_analysis_ids, save_analysis_results
from backend.api.exceptions import AnalysisNotFoundError, VideoProcessingError
from backend.api.provenance import (
    build_provenance,
    require_mock_allowed,
)

logger = logging.getLogger(__name__)

DEFAULT_FPS = 30.0


def resolve_video_fps(capture) -> float:
    """Read FPS from the container. Fall back when the value is missing or absurd."""
    raw = 0.0
    if capture is not None:
        try:
            raw = float(capture.get(cv2.CAP_PROP_FPS))
        except (TypeError, ValueError):
            raw = 0.0
    if not math.isfinite(raw) or raw < 1.0 or raw > 240.0:
        return DEFAULT_FPS
    return raw


def estimate_pixels_per_meter(field_analyzer, frame_width: float, frame_height: float) -> float:
    """Metres-per-pixel scale from the homography, or frame width / 105 m."""
    if frame_width <= 0:
        return 0.0
    homography = getattr(field_analyzer, "homography_matrix", None) if field_analyzer is not None else None
    if homography is not None:
        origin = (frame_width / 2.0, frame_height / 2.0)
        offset = (origin[0] + 40.0, origin[1])
        start = field_analyzer.pixel_to_field_coords(origin)
        end = field_analyzer.pixel_to_field_coords(offset)
        if start is not None and end is not None:
            metres = math.hypot(end[0] - start[0], end[1] - start[1])
            if metres >= 0.25:
                return 40.0 / metres
    return float(frame_width) / 105.0


class VideoPipeline:
    """Tracker, calibration, and tactical state owned by a single video."""

    def __init__(self, detector):
        from backend.core.tracking.tracker import PlayerTracker
        from backend.core.analysis.field_analyzer import FieldAnalyzer
        from backend.core.analysis.formation_analyzer import FormationAnalyzer
        from backend.core.analysis.tactical_events import TacticalEventDetector
        from backend.core.analysis.tactical_analyzer import TacticalAnalyzer

        self.detector = detector
        self.tracker = PlayerTracker()
        self.field_analyzer = FieldAnalyzer()
        self.formation_analyzer = FormationAnalyzer()
        self.event_detector = TacticalEventDetector()
        self.tactical_analyzer = TacticalAnalyzer(
            self.field_analyzer,
            self.formation_analyzer,
            self.event_detector,
        )

# Job status lives in this process-local dict while a video is processing.
# Nest gateway should persist progress on the Prisma Analysis row (source of truth
# for clients) by polling /analysis/{id}/status — do not treat this dict as durable.

# Core analysis modules
try:
    from backend.core.detection.detector import YOLODetector
    from backend.core.tracking.tracker import PlayerTracker
    from backend.core.analysis.field_analyzer import FieldAnalyzer
    from backend.core.analysis.formation_analyzer import FormationAnalyzer
    from backend.core.analysis.tactical_events import TacticalEventDetector
    from backend.core.analysis.tactical_analyzer import TacticalAnalyzer
    ANALYSIS_MODULES_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Failed to import ecosystem analysis modules: {e}")
    ANALYSIS_MODULES_AVAILABLE = False

class AnalysisService:
    _instance = None
    _storage: Dict[str, Dict] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AnalysisService, cls).__new__(cls)
            cls._instance._initialize_modules()
        return cls._instance

    def _initialize_modules(self):
        self.modules_available = ANALYSIS_MODULES_AVAILABLE
        self._weight_detector = None
        if self.modules_available and ANALYSIS_MODULES_AVAILABLE:
            try:
                # Weights are shared. Caches, tracks, and possession live on a VideoPipeline.
                self._weight_detector = YOLODetector()
                logger.info("✅ Analysis modules loaded successfully")
            except Exception as e:
                logger.error(f"⚠️ Error initializing analysis modules: {e}")
                self.modules_available = False
        else:
            logger.warning("⚠️ Analysis modules not available - using mock processor")

    def _new_pipeline(self) -> "VideoPipeline":
        if self._weight_detector is None:
            raise RuntimeError("Analysis modules are not available")
        return VideoPipeline(self._weight_detector.spawn())

    async def start_analysis(self, video_path: str, filename: str, analysis_id: Optional[str] = None) -> str:
        if not analysis_id:
            analysis_id = str(uuid.uuid4())
        
        self._storage[analysis_id] = {
            "status": "queued",
            "progress": 0,
            "video_path": video_path,
            "filename": filename
        }
        return analysis_id

    async def process_video(self, analysis_id: str, video_path: str):
        """Process video and store results with enhanced error handling"""
        try:
            if analysis_id not in self._storage:
                logger.error(f"Analysis ID {analysis_id} not found in storage")
                return
            
            self._storage[analysis_id]["status"] = "processing"
            self._storage[analysis_id]["progress"] = 0
            
            # Use mock processing if modules unavailable.
            # NOTE: job status is also mirrored to Nest Prisma Analysis rows by the gateway;
            # this in-memory `_storage` is process-local and lost on restart.
            if not self.modules_available:
                require_mock_allowed("Mock video analysis")
                await self._mock_video_processing(analysis_id, video_path)
                return
            
            if not Path(video_path).exists():
                raise VideoProcessingError(f"Video file not found: {video_path}")
            
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise VideoProcessingError(f"Could not open video file: {video_path}")
            
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = resolve_video_fps(cap)
            self._storage[analysis_id]["total_frames"] = total_frames
            self._storage[analysis_id]["fps"] = fps
            
            frame_count = 0
            frame_skip = 3
            results = []
            pipeline = self._new_pipeline()
            
            # Initialize tracker on first batch of detections
            tracker_initialized = False
            h, w = 0, 0

            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                if h == 0:
                    h, w = frame.shape[:2]

                frame_count += 1
                if frame_count % frame_skip != 0:
                    continue

                progress = min(int((frame_count / total_frames) * 100), 99)
                self._update_progress(analysis_id, progress, frame_count)

                if frame_count % 100 == 0:
                    logger.info(f"Processing frame {frame_count}/{total_frames} ({progress}%)")

                timestamp_s = frame_count / fps
                try:
                    pipeline.field_analyzer.detect_field(frame, timestamp=timestamp_s)
                except Exception as e:
                    logger.error(f"Field detection error: {e}")

                # Real pipeline: detect -> track -> formation/tactical/events
                try:
                    players, ball = pipeline.detector.detect(frame, use_cache=True)
                    pipeline.tracker.configure_kinematics(
                        fps=fps,
                        frame_stride=frame_skip,
                        pixels_per_meter=estimate_pixels_per_meter(pipeline.field_analyzer, w, h),
                    )
                    if not tracker_initialized and players:
                        pipeline.tracker.init_trackers(frame, players)
                        tracker_initialized = True
                    elif players or tracker_initialized:
                        pipeline.tracker.update(frame, players if players else [])

                    published = pipeline.tracker.iter_publishable()
                    if len(published) < 4:
                        continue

                    player_centers_px = [row[3] for row in published]
                    team_labels = [row[2] if row[2] is not None else -1 for row in published]
                    ball_center_px = None
                    if ball:
                        ball_center_px = (ball[0] + ball[2] / 2.0, ball[1] + ball[3] / 2.0)

                    # Convert to pitch coordinates (field if calibrated, else normalized)
                    player_positions_pitch: List[Tuple[float, float]] = []
                    field = pipeline.field_analyzer
                    if field.homography_matrix is not None:
                        for cx, cy in player_centers_px:
                            fp = field.pixel_to_field_coords((cx, cy))
                            if fp is not None:
                                player_positions_pitch.append(fp)
                        if len(player_positions_pitch) != len(player_centers_px):
                            player_positions_pitch = [
                                (cx / w * 105.0, cy / h * 68.0) for cx, cy in player_centers_px
                            ]
                    else:
                        for cx, cy in player_centers_px:
                            player_positions_pitch.append((cx / w * 105.0, cy / h * 68.0))

                    ball_position_pitch: Optional[Tuple[float, float]] = None
                    if ball_center_px:
                        if field.homography_matrix is not None:
                            ball_position_pitch = field.pixel_to_field_coords(ball_center_px)
                        if ball_position_pitch is None:
                            ball_position_pitch = (
                                ball_center_px[0] / w * 105.0,
                                ball_center_px[1] / h * 68.0,
                            )

                    if len(player_positions_pitch) < 4:
                        continue

                    raw_analysis = pipeline.tactical_analyzer.analyze_frame(
                        frame,
                        player_positions_pitch,
                        ball_position_pitch,
                        frame_number=frame_count,
                        team_labels=team_labels,
                        fps=fps,
                    )

                    # Emit result every N frames to limit storage
                    if frame_count % 15 == 0:
                        ar = self._build_analysis_result_from_raw(
                            frame_count, raw_analysis, w, h
                        )
                        results.append(ar)

                except Exception as e:
                    logger.warning(f"Frame {frame_count} analysis error: {e}")

            cap.release()
            mock_fallback = False
            if not results:
                require_mock_allowed("Empty-pipeline mock frame fallback")
                results.append(self._generate_mock_frame_result(max(1, frame_count)))
                mock_fallback = True

            self._complete_analysis(
                analysis_id,
                results,
                total_frames,
                mock=mock_fallback,
            )

        except Exception as e:
            logger.error(f"Critical error in video processing for {analysis_id}: {e}", exc_info=True)
            self._fail_analysis(analysis_id, str(e))

    def _update_progress(self, analysis_id: str, progress: int, frame_count: int):
        if analysis_id in self._storage:
            self._storage[analysis_id]["progress"] = progress
            self._storage[analysis_id]["current_frame"] = frame_count

    def _complete_analysis(
        self,
        analysis_id: str,
        results: List[AnalysisResult],
        total_frames: int,
        *,
        mock: bool = False,
        confidence: float = 0.85,
    ):
        if analysis_id not in self._storage:
            return
            
        summary = self._generate_summary(results)
        provenance = build_provenance(
            modules_available=self.modules_available and not mock,
            mock=mock or not self.modules_available,
            confidence=0.15 if mock else confidence,
        )
        
        self._storage[analysis_id].update({
            "status": "completed",
            "progress": 100,
            "results": results,
            "summary": summary,
            **provenance,
        })
        
        # Persistent storage
        try:
            metadata = {
                "total_frames": total_frames,
                "processed_frames": len(results) * 3, # Approx based on skip
                "filename": self._storage[analysis_id]["filename"],
                **provenance,
            }
            save_analysis_results(analysis_id, results, summary, metadata)
            logger.info(f"Analysis results saved for {analysis_id} (mock={mock})")
        except Exception as e:
            logger.error(f"Error saving results for {analysis_id}: {e}")

    def _fail_analysis(self, analysis_id: str, error_msg: str):
        if analysis_id in self._storage:
            self._storage[analysis_id]["status"] = "failed"
            self._storage[analysis_id]["error"] = error_msg

    def _build_analysis_result_from_raw(
        self,
        frame_count: int,
        raw: Dict[str, Any],
        frame_w: int,
        frame_h: int,
    ) -> AnalysisResult:
        """Convert tactical_analyzer output to API AnalysisResult."""
        ts = float(raw.get("timestamp", frame_count))
        formations = raw.get("formations")
        formation_model = None
        if formations and isinstance(formations, dict):
            formation_model = Formation(
                team1=str(formations.get("team1", "unknown")),
                team2=str(formations.get("team2", "unknown")),
            )
        events_raw = raw.get("events") or []
        events_list = []
        for ev in events_raw:
            if isinstance(ev, dict):
                pos = ev.get("position")
                if isinstance(pos, (list, tuple)) and len(pos) >= 2:
                    pos_obj = PlayerPosition(x=float(pos[0]), y=float(pos[1]))
                else:
                    pos_obj = None
                events_list.append(
                    TacticalEvent(
                        type=str(ev.get("type", "unknown")),
                        timestamp=float(ev.get("timestamp", ts)),
                        position=pos_obj,
                        team=ev.get("team"),
                        intensity=ev.get("intensity"),
                        phase=ev.get("phase"),
                        movement=ev.get("movement"),
                        player_position=pos_obj,
                        offside_line=ev.get("offside_line"),
                    )
                )
            # else skip non-dict events
        positioning = raw.get("positioning")
        if isinstance(positioning, dict):
            pos_model = Positioning(
                compactness=float(positioning.get("compactness", 0.5)),
                width=float(positioning.get("width", 0.6)),
                depth=float(positioning.get("depth", 0.4)),
                ball_attraction=float(positioning.get("ball_attraction", 0.5)),
            )
        else:
            pos_model = Positioning(compactness=0.5, width=0.6, depth=0.4, ball_attraction=0.5)
        insights = raw.get("tactical_insights") or []
        if isinstance(insights, list):
            insights = [str(i) for i in insights]
        else:
            insights = []
        return AnalysisResult(
            timestamp=ts,
            formations=formation_model,
            events=events_list,
            positioning=pos_model,
            tactical_insights=insights,
        )

    def _generate_mock_frame_result(self, frame_count: int) -> AnalysisResult:
        # Helper to generate structural data matching the API model
        return AnalysisResult(
            timestamp=frame_count,
            formations=Formation(team1="4-4-2", team2="4-3-3"),
            events=[],
            positioning=Positioning(compactness=0.5, width=0.6, depth=0.4, ball_attraction=0.5),
            tactical_insights=[],
        )

    def _generate_summary(self, results: List[AnalysisResult]) -> dict:
        """Build summary from actual analysis results."""
        events_detected: Dict[str, int] = {}
        formation_frequency: Dict[str, int] = {}
        compactness_list: List[float] = []
        width_list: List[float] = []
        depth_list: List[float] = []
        ball_attraction_list: List[float] = []

        for r in results:
            for ev in r.events or []:
                t = getattr(ev, "type", None) or (ev.get("type") if isinstance(ev, dict) else "unknown")
                events_detected[t] = events_detected.get(t, 0) + 1
            if r.formations:
                f = r.formations
                team1 = getattr(f, "team1", None) or (f.get("team1") if isinstance(f, dict) else "")
                team2 = getattr(f, "team2", None) or (f.get("team2") if isinstance(f, dict) else "")
                if team1:
                    formation_frequency[team1] = formation_frequency.get(team1, 0) + 1
                if team2:
                    formation_frequency[team2] = formation_frequency.get(team2, 0) + 1
            if r.positioning:
                p = r.positioning
                compactness_list.append(getattr(p, "compactness", p.get("compactness", 0.5)))
                width_list.append(getattr(p, "width", p.get("width", 0.6)))
                depth_list.append(getattr(p, "depth", p.get("depth", 0.4)))
                ball_attraction_list.append(getattr(p, "ball_attraction", p.get("ball_attraction", 0.5)))

        def avg(lst: List[float]) -> float:
            return sum(lst) / len(lst) if lst else 0.0

        return {
            "total_frames_analyzed": len(results),
            "events_detected": events_detected,
            "average_positioning": {
                "compactness": avg(compactness_list),
                "width": avg(width_list),
                "depth": avg(depth_list),
                "ball_attraction": avg(ball_attraction_list),
            },
            "formation_frequency": formation_frequency,
            "tactical_phases": {},
        }

    async def _mock_video_processing(self, analysis_id: str, video_path: str):
        """Generate mock analysis when dependencies are missing (dev only)."""
        require_mock_allowed("Mock video processing")
        logger.warning(
            "Running mock video processing for %s (ALLOW_MOCK_ANALYSIS) path=%s",
            analysis_id,
            video_path,
        )
        for i in range(10):
            await asyncio.sleep(0.5)
            self._update_progress(analysis_id, (i + 1) * 10, 0)

        mock_frame = self._generate_mock_frame_result(1)
        self._complete_analysis(analysis_id, [mock_frame], 0, mock=True, confidence=0.15)

    # Retrieval Methods
    def get_status(self, analysis_id: str) -> Optional[Dict]:
        if analysis_id in self._storage:
            return self._storage[analysis_id]
        
        # Check disk
        saved = load_analysis_results(analysis_id)
        if saved:
            return {
                "status": "completed",
                "progress": 100,
                "total_frames": saved.get("metadata", {}).get("total_frames")
            }
        return None

    def get_results(self, analysis_id: str) -> Optional[List[AnalysisResult]]:
        if analysis_id in self._storage:
            data = self._storage[analysis_id]
            if data["status"] == "completed":
                return data.get("results", [])
            return None # Or raise Error
            
        saved = load_analysis_results(analysis_id)
        if saved:
            # Conversion logic if needed, assuming saved is dicts
            return [AnalysisResult(**r) if isinstance(r, dict) else r for r in saved.get("results", [])]
        return None

    def get_result_payload(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        """Full result payload including provenance for gateway/clients."""
        results = self.get_results(analysis_id)
        if results is None:
            return None

        summary: Dict[str, Any] = {}
        provenance = build_provenance(
            modules_available=self.modules_available,
            mock=False,
        )

        if analysis_id in self._storage:
            data = self._storage[analysis_id]
            summary = data.get("summary") or self._generate_summary(results)
            provenance = build_provenance(
                modules_available=bool(data.get("modules_available", {}).get("analysis", self.modules_available)),
                mock=bool(data.get("mock", False)),
                confidence=data.get("confidence"),
                model_version=data.get("modelVersion"),
            )
            # Prefer fields already stamped on the job
            for key in ("degraded", "mock", "modelVersion", "confidence", "modules_available"):
                if key in data:
                    provenance[key] = data[key]
        else:
            saved = load_analysis_results(analysis_id)
            if saved:
                summary = saved.get("summary") or self._generate_summary(results)
                meta = saved.get("metadata") or {}
                provenance = build_provenance(
                    modules_available=bool(
                        (meta.get("modules_available") or {}).get("analysis", self.modules_available)
                    ),
                    mock=bool(meta.get("mock", False)),
                    confidence=meta.get("confidence"),
                    model_version=meta.get("modelVersion") or meta.get("model_version"),
                )
                for key in ("degraded", "mock", "modelVersion", "confidence", "modules_available"):
                    if key in meta:
                        provenance[key] = meta[key]

        return {
            "analysis_id": analysis_id,
            "results": results,
            "summary": summary,
            **provenance,
        }

    def list_analyses(self) -> List[Dict]:
        analyses = []
        seen_ids = set()
        # In-memory analyses
        for aid, data in self._storage.items():
            seen_ids.add(aid)
            analyses.append({
                "analysis_id": aid,
                "status": data["status"],
                "filename": data.get("filename", "Unknown"),
                "progress": data.get("progress", 0),
                "in_memory": True,
            })
        # Disk: include saved analyses not already in memory
        for aid in get_all_analysis_ids():
            if aid in seen_ids:
                continue
            seen_ids.add(aid)
            saved = load_analysis_results(aid)
            meta = (saved or {}).get("metadata", {})
            analyses.append({
                "analysis_id": aid,
                "status": "completed",
                "filename": meta.get("filename", "Unknown"),
                "progress": 100,
                "in_memory": False,
            })
        return analyses

# Singleton instance
analysis_service = AnalysisService()
