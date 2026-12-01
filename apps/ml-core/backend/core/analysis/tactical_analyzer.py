"""
Advanced Tactical Analyzer
===========================

This module provides comprehensive tactical analysis capabilities including:
- Real-time frame-by-frame tactical analysis
- Advanced positioning metrics and spatial analysis
- Tactical phase detection with hysteresis and player-distribution awareness
- Voronoi-based space control computation
- Adaptive pressure zone analysis with directional tracking
- Momentum tracking across multiple signal channels
- Danger zone detection based on positions and ball trajectory
- Formation stability and effectiveness tracking
- Performance metrics and insights generation
- Match summary and statistical aggregation

Refactored to delegate complex calculations to dedicated sub-modules.
"""

import numpy as np
import logging
from typing import Dict, List, Any, Optional, Tuple
from collections import defaultdict, deque
from dataclasses import asdict
from datetime import datetime
import time
import math

from backend.core.analysis.models import TacticalMetrics, TacticalInsight
from backend.core.analysis.metrics.positioning import PositioningCalculator
from backend.core.analysis.metrics.insights import InsightGenerator
from backend.core.analysis.phase_segmentation import SET_PIECE_EVENT_TYPES
from backend.core.analysis.teams import canonical_team

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Field constants (standard pitch: 105 x 68 m)
# ---------------------------------------------------------------------------
FIELD_LENGTH = 105.0
FIELD_WIDTH = 68.0
THIRD_LINE_DEF = FIELD_LENGTH / 3.0       # 35 m
THIRD_LINE_ATK = 2.0 * FIELD_LENGTH / 3.0  # 70 m

# Voronoi grid resolution (~5 m x ~5 m cells)
GRID_COLS = 21  # along length
GRID_ROWS = 14  # along width

# Momentum decay half-life (in frames at 30 fps)
MOMENTUM_HALF_LIFE_FRAMES = 150  # ~5 seconds


class TacticalAnalyzer:
    """
    Advanced tactical analyzer with sophisticated algorithms for comprehensive
    match analysis and tactical insights generation.
    """

    def __init__(self, field_analyzer, formation_analyzer, event_detector):
        self.field_analyzer = field_analyzer
        self.formation_analyzer = formation_analyzer
        self.event_detector = event_detector

        # Analysis state
        self.analysis_history: deque = deque(maxlen=10000)
        self.metrics_history: deque = deque(maxlen=1000)
        self.formation_history: deque = deque(maxlen=500)

        # Phase detection state (hysteresis)
        self._phase_buffer: deque = deque(maxlen=10)  # recent raw phase readings
        self._confirmed_phase: str = 'unknown'
        self._phase_confirm_threshold: int = 3  # consecutive frames to confirm

        # Ball position history for trajectory estimation
        self._ball_history: deque = deque(maxlen=30)  # ~1 s at 30 fps

        # Momentum state
        self._momentum_events: deque = deque(maxlen=200)
        self._ball_territory_frames: deque = deque(maxlen=300)  # 10 s window

        # Pre-compute the Voronoi grid cell centres (once)
        cell_w = FIELD_LENGTH / GRID_COLS
        cell_h = FIELD_WIDTH / GRID_ROWS
        self._grid_centres = np.array([
            (c * cell_w + cell_w / 2.0, r * cell_h + cell_h / 2.0)
            for r in range(GRID_ROWS)
            for c in range(GRID_COLS)
        ])  # shape (GRID_ROWS * GRID_COLS, 2)
        self._grid_col_indices = np.array([
            c for r in range(GRID_ROWS) for c in range(GRID_COLS)
        ])

        # Match summary data
        self.match_summary_data = {
            'total_frames_analyzed': 0,
            'events_detected': defaultdict(int),
            'average_positioning': defaultdict(list),
            'formation_frequency': defaultdict(int),
            'formation_stability': {},
            'tactical_phases': defaultdict(int),
            'phase_transitions': [],
            'performance_trends': defaultdict(list),
            'key_moments': [],
            'tactical_evolution': [],
            'possession_stats': {
                'team1': {'duration': 0, 'percentage': 0.0},
                'team2': {'duration': 0, 'percentage': 0.0}
            },
            'pressure_zones': defaultdict(int),
            'space_control_zones': defaultdict(float),
            'transition_speeds': [],
            'defensive_actions': defaultdict(int),
            'attacking_actions': defaultdict(int),
            'momentum_history': [],
        }

        # Performance tracking
        self.analysis_times = deque(maxlen=100)
        self.last_analysis_time = None

        # Caching
        self._positioning_cache = {}
        self._insights_cache = {}
        self._cache_ttl = 30

    # -----------------------------------------------------------------------
    # Main entry point
    # -----------------------------------------------------------------------
    def analyze_frame(self, frame, player_positions: List[Tuple[float, float]],
                     ball_position: Optional[Tuple[float, float]],
                     frame_number: int = 0,
                     team_labels: Optional[List[int]] = None,
                     fps: float = 30.0) -> Dict[str, Any]:
        """
        Perform comprehensive tactical analysis for current frame.

        Parameters
        ----------
        frame : array-like
            Raw video frame (unused by core analysis but forwarded to sub-modules).
        player_positions : list of (x, y)
            All detected player positions in pitch coordinates (metres).
        ball_position : (x, y) or None
            Ball position in pitch coordinates, if detected.
        frame_number : int
            Sequential frame index (used for timestamp derivation).
        team_labels : list of int or None
            Per-player team label (0 = team1, 1 = team2).  When *None* the
            analyser infers teams by splitting on the median x-coordinate.
        """
        start_time = time.time()
        safe_fps = float(fps) if fps and fps > 1.0 else 30.0
        timestamp = frame_number / safe_fps if frame_number > 0 else len(self.analysis_history) / safe_fps

        try:
            analysis = {
                'timestamp': timestamp,
                'frame_number': frame_number,
                'formations': None,
                'events': [],
                'positioning': None,
                'tactical_metrics': None,
                'tactical_insights': [],
                'phase': 'unknown',
                'possession': None,
                'pressure_zones': [],
                'space_control': {},
                'momentum': {'team1': 0.0, 'team2': 0.0},
                'danger_zones': [],
                'confidence': 0.0
            }

            # Validate input
            if not player_positions or len(player_positions) < 4:
                analysis['confidence'] = 0.1
                return analysis

            team_labels = self._resolve_team_labels(player_positions, team_labels)

            team1_pos = [p for p, t in zip(player_positions, team_labels) if t == 0]
            team2_pos = [p for p, t in zip(player_positions, team_labels) if t == 1]

            # Update ball history for trajectory
            if ball_position is not None:
                self._ball_history.append((ball_position, timestamp))

            # Formation detection
            if len(player_positions) >= 8:
                try:
                    formations = self.formation_analyzer.detect_formation(
                        player_positions,
                        self.field_analyzer,
                        jersey_color_labels=team_labels,
                        timestamp=timestamp,
                        positions_are_pixels=False,
                    )
                    if formations:
                        analysis['formations'] = formations
                        self._track_formation_stability(formations, timestamp)
                except Exception as e:
                    logger.error(f"Formation detection error: {e}")
                    analysis['formations'] = {'team1': 'unknown', 'team2': 'unknown'}

            # Event detection
            try:
                frame_data = {
                    'player_positions': player_positions,
                    'ball_position': ball_position,
                    'timestamp': timestamp,
                    'frame_number': frame_number,
                    'team_labels': team_labels,
                }
                events = self.event_detector.detect_events(frame_data)
                analysis['events'] = events

                # Detect tactical phase (improved)
                analysis['phase'] = self._detect_tactical_phase(
                    events, ball_position, player_positions, team_labels
                )

            except Exception as e:
                logger.error(f"Event detection error: {e}")
                analysis['events'] = []

            # Positioning analysis (delegated)
            try:
                positioning, metrics = PositioningCalculator.calculate(player_positions, ball_position)
                analysis['positioning'] = positioning
                analysis['tactical_metrics'] = metrics
                self.metrics_history.append(metrics)

            except Exception as e:
                logger.error(f"Positioning analysis error: {e}", exc_info=True)
                analysis['positioning'] = PositioningCalculator._get_default_positioning()
                analysis['tactical_metrics'] = PositioningCalculator._get_default_metrics()

            # Pressure zone analysis (adaptive)
            if ball_position:
                try:
                    analysis['pressure_zones'] = self._analyze_pressure_zones(
                        ball_position, player_positions, team_labels, analysis['phase']
                    )
                except Exception as e:
                    logger.error(f"Pressure zone analysis error: {e}")

            # Space control analysis (Voronoi-based)
            try:
                analysis['space_control'] = self._analyze_space_control(
                    player_positions, ball_position, team_labels
                )
            except Exception as e:
                logger.error(f"Space control analysis error: {e}")

            # Momentum tracking
            try:
                analysis['momentum'] = self._calculate_momentum(
                    events, ball_position, frame_number
                )
            except Exception as e:
                logger.error(f"Momentum calculation error: {e}")

            # Danger zone detection
            try:
                analysis['danger_zones'] = self._detect_danger_zones(
                    player_positions, ball_position, team_labels
                )
            except Exception as e:
                logger.error(f"Danger zone detection error: {e}")

            # Insight generation (delegated)
            try:
                insights = InsightGenerator.generate(analysis, player_positions, ball_position, timestamp)
                analysis['tactical_insights'] = insights
            except Exception as e:
                logger.error(f"Insights generation error: {e}", exc_info=True)
                analysis['tactical_insights'] = []

            # Calculate overall confidence
            analysis['confidence'] = self._calculate_analysis_confidence(analysis)

            # Update match summary
            self._update_match_summary_enhanced(analysis)

            # Store in history
            self.analysis_history.append(analysis)

            # Performance tracking
            analysis_time = time.time() - start_time
            self.analysis_times.append(analysis_time)
            self.last_analysis_time = analysis_time

            return analysis

        except Exception as e:
            logger.critical(f"Critical error in frame analysis: {e}", exc_info=True)
            return {
                'timestamp': timestamp,
                'frame_number': frame_number,
                'error': str(e),
                'confidence': 0.0
            }

    # -----------------------------------------------------------------------
    # Team label inference
    # -----------------------------------------------------------------------
    @staticmethod
    def _infer_team_labels(player_positions: List[Tuple[float, float]]) -> List[int]:
        """
        Naively split players into two teams by median x-coordinate.
        Players with x < median are labelled team 0, the rest team 1.
        """
        xs = [p[0] for p in player_positions]
        median_x = float(np.median(xs))
        return [0 if x < median_x else 1 for x in xs]

    def _resolve_team_labels(
        self,
        player_positions: List[Tuple[float, float]],
        team_labels: Optional[List[int]],
    ) -> List[int]:
        """Use jersey labels when present and fill only the missing ones from x-position."""
        if not team_labels or len(team_labels) != len(player_positions):
            return self._infer_team_labels(player_positions)
        if all(label in (0, 1) for label in team_labels):
            return [int(label) for label in team_labels]
        inferred = self._infer_team_labels(player_positions)
        resolved = []
        for index, label in enumerate(team_labels):
            resolved.append(int(label) if label in (0, 1) else inferred[index])
        return resolved

    # -----------------------------------------------------------------------
    # 1. Smarter Phase Detection
    # -----------------------------------------------------------------------
    def _detect_tactical_phase(
        self,
        events: List[Dict],
        ball_position: Optional[Tuple[float, float]],
        player_positions: List[Tuple[float, float]],
        team_labels: List[int],
    ) -> str:
        """
        Detect the current tactical phase with several improvements over the
        naive ball-x-threshold approach:

        * Player-distribution awareness: if the majority of a team's players
          occupy the attacking third the phase is 'attacking' regardless of
          where the ball is.
        * Build-up detection: ball in own half, moving forward, with short
          lateral/forward passes => 'build_up'.
        * Set-piece recognition: when an event with a set-piece type is present
          the phase is immediately 'set_piece' (no hysteresis).
        * Hysteresis: a candidate phase must be observed for at least
          ``_phase_confirm_threshold`` consecutive frames before the confirmed
          phase changes.  This prevents flickering at zone boundaries.
        """

        # ------ immediate overrides (no hysteresis) ------
        event_types = {e.get('type', '') for e in events}
        if event_types & SET_PIECE_EVENT_TYPES:
            self._confirmed_phase = 'set_piece'
            self._phase_buffer.clear()
            return 'set_piece'

        # ------ compute raw candidate phase ------
        candidate = self._raw_phase_candidate(
            events, ball_position, player_positions, team_labels
        )

        # ------ hysteresis: require N consecutive identical readings ------
        self._phase_buffer.append(candidate)

        # Check if the last N readings are all the same
        if len(self._phase_buffer) >= self._phase_confirm_threshold:
            recent = list(self._phase_buffer)[-self._phase_confirm_threshold:]
            if all(p == recent[0] for p in recent):
                if recent[0] != self._confirmed_phase:
                    # Record the transition
                    self.match_summary_data['phase_transitions'].append({
                        'from': self._confirmed_phase,
                        'to': recent[0],
                        'frame': len(self.analysis_history),
                    })
                    self._confirmed_phase = recent[0]

        return self._confirmed_phase

    def _raw_phase_candidate(
        self,
        events: List[Dict],
        ball_position: Optional[Tuple[float, float]],
        player_positions: List[Tuple[float, float]],
        team_labels: List[int],
    ) -> str:
        """
        Determine the raw (un-smoothed) phase candidate for one frame.
        """

        # --- event-level hints (highest priority after set-pieces) ---
        event_types = [e.get('type', '') for e in events]
        if 'attacking_phase' in event_types:
            return 'attacking'
        if 'defensive_phase' in event_types:
            return 'defensive'
        if any('transition' in t.lower() for t in event_types):
            return 'transition'

        # --- player-distribution heuristic ---
        team1_pos = [p for p, t in zip(player_positions, team_labels) if t == 0]
        team2_pos = [p for p, t in zip(player_positions, team_labels) if t == 1]

        # For team 1 (attacks towards x = 105) count players in attacking third
        t1_atk = sum(1 for p in team1_pos if p[0] > THIRD_LINE_ATK) if team1_pos else 0
        t1_def = sum(1 for p in team1_pos if p[0] < THIRD_LINE_DEF) if team1_pos else 0
        t1_total = max(len(team1_pos), 1)

        # If more than half the outfield players are in the attacking third,
        # it is clearly an attacking phase.
        if t1_atk / t1_total > 0.5:
            return 'attacking'
        if t1_def / t1_total > 0.5:
            return 'defensive'

        # --- build-up detection ---
        if ball_position and self._is_build_up(ball_position):
            return 'build_up'

        # --- fallback: ball position zones ---
        if ball_position:
            bx = ball_position[0]
            if bx < THIRD_LINE_DEF:
                return 'defensive'
            elif bx > THIRD_LINE_ATK:
                return 'attacking'
            else:
                return 'transition'

        return 'unknown'

    def _is_build_up(self, ball_position: Tuple[float, float]) -> bool:
        """
        Return True when the ball is in the team's own half, but is moving
        forward steadily (i.e. short progressive passes / carries).
        Requires at least 5 samples in ball history.
        """
        if len(self._ball_history) < 5:
            return False

        bx = ball_position[0]
        if bx > FIELD_LENGTH / 2.0:
            # Ball is already past the halfway line; not build-up.
            return False

        # Check forward progression: compare average x over the last 5 samples
        # to the average x over the 5 samples before that.
        recent = list(self._ball_history)
        recent_xs = [p[0] for p, _ in recent[-5:]]
        avg_recent = np.mean(recent_xs)

        if len(recent) >= 10:
            older_xs = [p[0] for p, _ in recent[-10:-5]]
            avg_older = np.mean(older_xs)
        else:
            avg_older = recent_xs[0]

        forward_delta = avg_recent - avg_older

        # Ball must be moving forward (positive x) but not too fast (that
        # would be a long ball / counter rather than patient build-up).
        return 0.5 < forward_delta < 8.0

    # -----------------------------------------------------------------------
    # 2. Voronoi-based Space Control
    # -----------------------------------------------------------------------
    def _analyze_space_control(
        self,
        player_positions: List[Tuple[float, float]],
        ball_position: Optional[Tuple[float, float]],
        team_labels: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """
        Compute spatial dominance using a discretised Voronoi approximation.

        The pitch is divided into a *GRID_COLS x GRID_ROWS* grid (~5 m cells).
        For every cell the nearest player is found; the cell is assigned to
        that player's team.  The method then aggregates cell counts per zone
        (defensive third, midfield, attacking third, left/center/right) and
        returns percentages for each team.
        """
        if not player_positions or len(player_positions) < 2:
            return {}

        positions = np.array(player_positions)  # (N, 2)

        # Fall back to inference if no labels
        if team_labels is None:
            team_labels = self._infer_team_labels(player_positions)
        labels = np.array(team_labels)  # (N,)

        # Compute distances from every grid centre to every player
        # grid_centres: (G, 2), positions: (N, 2) -> dists: (G, N)
        diff = self._grid_centres[:, np.newaxis, :] - positions[np.newaxis, :, :]
        dists = np.sqrt(np.sum(diff ** 2, axis=2))  # (G, N)

        nearest_player = np.argmin(dists, axis=1)   # (G,)
        cell_team = labels[nearest_player]           # (G,) values 0 or 1

        total_cells = len(cell_team)
        team1_mask = cell_team == 0
        team2_mask = cell_team == 1

        # --- overall control ---
        overall = {
            'team1_pct': float(np.sum(team1_mask)) / total_cells,
            'team2_pct': float(np.sum(team2_mask)) / total_cells,
        }

        # --- zone-level breakdown ---
        col_idx = self._grid_col_indices  # column index per cell
        col_boundaries = {
            'defensive_third': (0, GRID_COLS // 3),
            'midfield_third': (GRID_COLS // 3, 2 * GRID_COLS // 3),
            'attacking_third': (2 * GRID_COLS // 3, GRID_COLS),
        }

        row_idx = np.array([r for r in range(GRID_ROWS) for _ in range(GRID_COLS)])
        row_boundaries = {
            'left_wing': (0, GRID_ROWS // 3),
            'center': (GRID_ROWS // 3, 2 * GRID_ROWS // 3),
            'right_wing': (2 * GRID_ROWS // 3, GRID_ROWS),
        }

        zones: Dict[str, Any] = {}

        for zone_name, (lo, hi) in col_boundaries.items():
            mask = (col_idx >= lo) & (col_idx < hi)
            zone_total = max(int(np.sum(mask)), 1)
            zones[zone_name] = {
                'team1_pct': float(np.sum(team1_mask & mask)) / zone_total,
                'team2_pct': float(np.sum(team2_mask & mask)) / zone_total,
                'cell_count': zone_total,
            }

        for zone_name, (lo, hi) in row_boundaries.items():
            mask = (row_idx >= lo) & (row_idx < hi)
            zone_total = max(int(np.sum(mask)), 1)
            zones[zone_name] = {
                'team1_pct': float(np.sum(team1_mask & mask)) / zone_total,
                'team2_pct': float(np.sum(team2_mask & mask)) / zone_total,
                'cell_count': zone_total,
            }

        return {
            'overall': overall,
            'zones': zones,
            'grid_shape': (GRID_ROWS, GRID_COLS),
            'cell_teams': cell_team.tolist(),  # full grid for heatmap rendering
        }

    # -----------------------------------------------------------------------
    # 3. Adaptive Pressure Zones
    # -----------------------------------------------------------------------
    _PHASE_PRESSURE_RADII: Dict[str, List[Tuple[float, str]]] = {
        # (radius_metres, zone_label)
        'attacking':   [(10, 'high'), (20, 'medium'), (35, 'low')],
        'defensive':   [(12, 'high'), (25, 'medium'), (40, 'low')],
        'transition':  [(15, 'high'), (30, 'medium'), (50, 'low')],
        'build_up':    [(18, 'high'), (35, 'medium'), (55, 'low')],
        'set_piece':   [( 8, 'high'), (15, 'medium'), (25, 'low')],
        'unknown':     [(15, 'high'), (30, 'medium'), (50, 'low')],
    }

    def _analyze_pressure_zones(
        self,
        ball_position: Tuple[float, float],
        player_positions: List[Tuple[float, float]],
        team_labels: Optional[List[int]] = None,
        phase: str = 'unknown',
    ) -> List[Dict[str, Any]]:
        """
        Analyse pressure zones around the ball with:
        * Phase-adaptive radii (tighter when pressing, wider in build-up).
        * Team-awareness: only opposing-team players are counted as pressing.
        * Pressure direction: the mean angle from pressuring players to the ball,
          expressed as (dx, dy) unit vector and a compass label.
        """
        ball_arr = np.array(ball_position)

        # Determine which team is in possession (closest player to ball)
        if team_labels is None:
            team_labels = self._infer_team_labels(player_positions)

        dists_to_ball = [np.linalg.norm(np.array(p) - ball_arr) for p in player_positions]
        closest_idx = int(np.argmin(dists_to_ball))
        possession_team = team_labels[closest_idx]

        # Opposing players only
        opp_positions = np.array([
            p for p, t in zip(player_positions, team_labels) if t != possession_team
        ])

        if len(opp_positions) == 0:
            return []

        opp_dists = np.linalg.norm(opp_positions - ball_arr, axis=1)

        radii_config = self._PHASE_PRESSURE_RADII.get(
            phase, self._PHASE_PRESSURE_RADII['unknown']
        )

        zones: List[Dict[str, Any]] = []
        for radius, zone_type in radii_config:
            in_zone_mask = opp_dists <= radius
            count = int(np.sum(in_zone_mask))
            if count == 0:
                continue

            in_zone_positions = opp_positions[in_zone_mask]

            # Direction: mean vector from ball to pressuring players (points
            # *towards* the source of pressure).
            direction_vectors = in_zone_positions - ball_arr  # (K, 2)
            mean_dir = np.mean(direction_vectors, axis=0)
            norm = np.linalg.norm(mean_dir)
            if norm > 1e-6:
                unit_dir = mean_dir / norm
            else:
                unit_dir = np.array([0.0, 0.0])

            compass = self._vector_to_compass(unit_dir)

            zones.append({
                'type': zone_type,
                'radius': radius,
                'player_count': count,
                'intensity': count / max(len(opp_positions), 1),
                'pressure_direction': {
                    'dx': float(unit_dir[0]),
                    'dy': float(unit_dir[1]),
                    'compass': compass,
                },
            })

        return zones

    @staticmethod
    def _vector_to_compass(v: np.ndarray) -> str:
        """Convert a 2-D unit vector to an 8-point compass label."""
        angle = math.atan2(v[1], v[0])  # radians, 0 = east
        deg = math.degrees(angle) % 360
        labels = ['E', 'NE', 'N', 'NW', 'W', 'SW', 'S', 'SE']
        idx = int((deg + 22.5) // 45) % 8
        return labels[idx]

    # -----------------------------------------------------------------------
    # 4. Momentum Tracking
    # -----------------------------------------------------------------------
    # Weights for different event types (positive = favours the team that
    # triggered the event).
    _MOMENTUM_EVENT_WEIGHTS: Dict[str, float] = {
        'goal':             1.00,
        'shot_on_target':   0.40,
        'shot':             0.20,
        'corner_kick':      0.15,
        'free_kick':        0.10,
        'possession_gain':  0.15,
        'pressing':         0.08,
        'counter_attack':   0.30,
        'interception':     0.12,
        'tackle':           0.10,
    }

    def _calculate_momentum(
        self,
        events: List[Dict[str, Any]],
        ball_position: Optional[Tuple[float, float]],
        frame_number: int,
    ) -> Dict[str, float]:
        """
        Track match momentum as a per-team score in [-1.0, +1.0].

        The score blends three signals:
        1. **Event recency** -- recent goals, shots, possession changes etc.
           are weighted by type and decay exponentially with age.
        2. **Ball territory** -- the fraction of recent frames the ball has
           spent in each half.
        3. A final tanh squash keeps the value bounded.
        """
        # --- record new events ---
        for ev in events:
            ev_type = ev.get('type', '')
            weight = self._MOMENTUM_EVENT_WEIGHTS.get(ev_type, 0.0)
            if weight > 0:
                # Try to determine which team triggered it.  Fall back to
                # 'team1' if unspecified.
                team = canonical_team(ev.get('team')) or 'team1'
                self._momentum_events.append({
                    'frame': frame_number,
                    'weight': weight,
                    'team': team,
                })

        # --- record ball territory ---
        if ball_position is not None:
            half = 'team2' if ball_position[0] > FIELD_LENGTH / 2.0 else 'team1'
            self._ball_territory_frames.append(half)

        # --- compute event momentum ---
        decay_lambda = math.log(2) / MOMENTUM_HALF_LIFE_FRAMES
        team_scores = {'team1': 0.0, 'team2': 0.0}
        for entry in self._momentum_events:
            age = max(frame_number - entry['frame'], 0)
            decayed = entry['weight'] * math.exp(-decay_lambda * age)
            team_scores[entry['team']] += decayed

        # --- compute territory momentum ---
        if self._ball_territory_frames:
            territory = list(self._ball_territory_frames)
            t2_count = sum(1 for t in territory if t == 'team2')
            t1_terr = 1.0 - t2_count / len(territory)
            t2_terr = t2_count / len(territory)
        else:
            t1_terr = 0.5
            t2_terr = 0.5

        # Blend: 70% events, 30% territory
        raw_team1 = 0.7 * team_scores['team1'] + 0.3 * t1_terr
        raw_team2 = 0.7 * team_scores['team2'] + 0.3 * t2_terr

        # Net momentum: positive = team1 dominant
        net = raw_team1 - raw_team2
        momentum_team1 = math.tanh(net)
        momentum_team2 = -momentum_team1

        result = {
            'team1': round(momentum_team1, 4),
            'team2': round(momentum_team2, 4),
        }

        self.match_summary_data['momentum_history'].append({
            'frame': frame_number,
            **result,
        })

        return result

    # -----------------------------------------------------------------------
    # 5. Danger Zone Detection
    # -----------------------------------------------------------------------
    def _detect_danger_zones(
        self,
        player_positions: List[Tuple[float, float]],
        ball_position: Optional[Tuple[float, float]],
        team_labels: Optional[List[int]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Identify areas on the pitch where attacks are most likely to originate,
        given current positions and ball trajectory.

        Danger is evaluated from **team 1's attacking perspective** (towards
        x = 105).  A symmetrical entry is added for team 2.

        Signals used:
        * **Numerical superiority** in the attacking third -- clusters of
          attackers that outnumber nearby defenders.
        * **Ball trajectory** -- if the ball is heading towards the box area
          the danger is amplified.
        * **Proximity to goal** -- positions closer to the goal line carry
          higher base danger.

        Returns a list of danger zone dicts, each with a centre point, radius,
        danger score (0-1), and the team that benefits.
        """
        if not player_positions or len(player_positions) < 4:
            return []

        if team_labels is None:
            team_labels = self._infer_team_labels(player_positions)

        zones: List[Dict[str, Any]] = []

        for attacking_team, goal_x, atk_third_lo in [
            (0, FIELD_LENGTH, THIRD_LINE_ATK),
            (1, 0.0, 0.0),
        ]:
            atk_pos = np.array([
                p for p, t in zip(player_positions, team_labels)
                if t == attacking_team
            ])
            def_pos = np.array([
                p for p, t in zip(player_positions, team_labels)
                if t != attacking_team
            ])

            if len(atk_pos) == 0:
                continue

            # Filter attackers in the attacking third
            if attacking_team == 0:
                atk_in_third = atk_pos[atk_pos[:, 0] > atk_third_lo]
            else:
                atk_in_third = atk_pos[atk_pos[:, 0] < THIRD_LINE_DEF]

            if len(atk_in_third) == 0:
                continue

            # For each attacker in the third, compute a local danger score.
            goal_centre = np.array([goal_x, FIELD_WIDTH / 2.0])

            for atk_p in atk_in_third:
                dist_to_goal = float(np.linalg.norm(atk_p - goal_centre))
                proximity_score = max(0.0, 1.0 - dist_to_goal / FIELD_LENGTH)

                # Numerical superiority: count defenders within 15 m
                if len(def_pos) > 0:
                    def_dists = np.linalg.norm(def_pos - atk_p, axis=1)
                    nearby_defs = int(np.sum(def_dists < 15.0))
                else:
                    nearby_defs = 0

                nearby_atks = int(np.sum(
                    np.linalg.norm(atk_in_third - atk_p, axis=1) < 15.0
                ))

                superiority = max(0.0, (nearby_atks - nearby_defs) / max(nearby_atks, 1))

                # Ball trajectory bonus
                trajectory_bonus = 0.0
                if ball_position is not None and len(self._ball_history) >= 3:
                    ball_vel = self._estimate_ball_velocity()
                    if ball_vel is not None:
                        # Project ball 1 second ahead
                        projected = np.array(ball_position) + ball_vel
                        dist_proj_to_atk = float(np.linalg.norm(projected - atk_p))
                        if dist_proj_to_atk < 20.0:
                            trajectory_bonus = 0.3 * max(0.0, 1.0 - dist_proj_to_atk / 20.0)

                danger_score = min(1.0, 0.4 * proximity_score + 0.35 * superiority + 0.25 * trajectory_bonus)

                if danger_score > 0.15:
                    team_label = f'team{attacking_team + 1}'
                    zones.append({
                        'centre': (float(atk_p[0]), float(atk_p[1])),
                        'radius': 12.0,
                        'danger_score': round(danger_score, 3),
                        'attacking_team': team_label,
                        'factors': {
                            'proximity': round(proximity_score, 3),
                            'superiority': round(superiority, 3),
                            'trajectory_bonus': round(trajectory_bonus, 3),
                        },
                    })

        # Sort by descending danger
        zones.sort(key=lambda z: z['danger_score'], reverse=True)
        return zones

    def _estimate_ball_velocity(self) -> Optional[np.ndarray]:
        """
        Estimate the ball velocity (metres per second) from the most recent
        ball history entries.  Returns None if insufficient data.
        """
        if len(self._ball_history) < 3:
            return None
        recent = list(self._ball_history)[-5:]
        if len(recent) < 2:
            return None
        p0, t0 = recent[0]
        p1, t1 = recent[-1]
        dt = t1 - t0
        if dt < 1e-6:
            return None
        vel = (np.array(p1) - np.array(p0)) / dt
        return vel

    # -----------------------------------------------------------------------
    # Formation tracking
    # -----------------------------------------------------------------------
    def _track_formation_stability(self, formations: Dict[str, str], timestamp: float):
        """Track formation stability over time."""
        for team, formation in formations.items():
            if formation != 'unknown':
                self.formation_history.append({
                    'team': team,
                    'formation': formation,
                    'timestamp': timestamp
                })

    # -----------------------------------------------------------------------
    # Confidence
    # -----------------------------------------------------------------------
    def _calculate_analysis_confidence(self, analysis: Dict) -> float:
        """Calculate overall confidence in analysis."""
        confidence = 0.5
        if analysis.get('tactical_metrics'):
            confidence += 0.15
        if analysis.get('formations'):
            confidence += 0.1
        if len(analysis.get('events', [])) > 0:
            confidence += 0.1
        if analysis.get('phase') != 'unknown':
            confidence += 0.05
        if analysis.get('space_control', {}).get('overall'):
            confidence += 0.05
        if analysis.get('danger_zones'):
            confidence += 0.05
        return min(1.0, confidence)

    # -----------------------------------------------------------------------
    # Match summary
    # -----------------------------------------------------------------------
    def _update_match_summary_enhanced(self, analysis: Dict):
        """Update match summary with enhanced tracking."""
        self.match_summary_data['total_frames_analyzed'] += 1

        for event in analysis.get('events', []):
            event_type = event.get('type', 'unknown')
            self.match_summary_data['events_detected'][event_type] += 1

        if analysis.get('formations'):
            for team, formation in analysis['formations'].items():
                if formation != 'unknown':
                    self.match_summary_data['formation_frequency'][formation] += 1

        phase = analysis.get('phase', 'unknown')
        if phase != 'unknown':
            self.match_summary_data['tactical_phases'][phase] += 1

        if analysis.get('tactical_metrics'):
            metrics = analysis['tactical_metrics']
            for field in ['compactness', 'width', 'depth', 'ball_attraction']:
                value = getattr(metrics, field, None)
                if value is not None:
                    self.match_summary_data['average_positioning'][field].append(value)

        for zone in analysis.get('pressure_zones', []):
            zone_type = zone.get('type', 'unknown')
            self.match_summary_data['pressure_zones'][zone_type] += 1

    # -----------------------------------------------------------------------
    # Public query helpers
    # -----------------------------------------------------------------------
    def get_match_summary(self) -> Dict[str, Any]:
        """Get comprehensive match summary with enhanced statistics."""
        summary = self.match_summary_data.copy()

        # Calculate averages for positioning metrics
        for metric in summary['average_positioning']:
            values = summary['average_positioning'][metric]
            if values:
                summary['average_positioning'][metric] = {
                    'mean': float(np.mean(values)),
                    'std': float(np.std(values)),
                    'min': float(np.min(values)),
                    'max': float(np.max(values)),
                    'samples': len(values)
                }

        # Calculate formation stability
        if self.formation_history:
            formation_changes = {}
            for entry in self.formation_history:
                team = entry['team']
                if team not in formation_changes:
                    formation_changes[team] = []
                formation_changes[team].append(entry['formation'])

            for team, formations in formation_changes.items():
                unique_formations = len(set(formations))
                stability = 1.0 - (unique_formations - 1) / max(1, len(formations))
                summary['formation_stability'][team] = {
                    'stability': float(stability),
                    'unique_formations': unique_formations,
                    'total_changes': unique_formations - 1
                }

        # Calculate phase percentages
        total_phases = sum(summary['tactical_phases'].values())
        if total_phases > 0:
            for phase in summary['tactical_phases']:
                summary['tactical_phases'][phase] = {
                    'count': summary['tactical_phases'][phase],
                    'percentage': summary['tactical_phases'][phase] / total_phases
                }

        # Performance statistics
        if self.analysis_times:
            summary['performance'] = {
                'average_analysis_time': float(np.mean(self.analysis_times)),
                'max_analysis_time': float(np.max(self.analysis_times)),
                'min_analysis_time': float(np.min(self.analysis_times)),
                'total_frames': len(self.analysis_times)
            }

        return summary

    def get_recent_insights(self, last_n: int = 10) -> List[Dict[str, Any]]:
        """Get recent tactical insights."""
        all_insights = []
        for analysis in list(self.analysis_history)[-last_n:]:
            all_insights.extend(analysis.get('tactical_insights', []))
        return all_insights[-last_n:]

    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        if not self.analysis_times:
            return {}

        return {
            'average_time': float(np.mean(self.analysis_times)),
            'max_time': float(np.max(self.analysis_times)),
            'min_time': float(np.min(self.analysis_times)),
            'total_analyses': len(self.analysis_times),
            'last_analysis_time': self.last_analysis_time
        }
