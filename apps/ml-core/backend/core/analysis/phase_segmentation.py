"""
Phase-of-Play Segmentation
============================

Standalone, reusable phase-of-play classifier that segments a match into
tactical phases: Build-up, Mid-block, Final-third, Transition, Set-piece.

Unlike the inline ``_detect_tactical_phase`` helper in ``tactical_analyzer.py``,
this module tracks full segment history, provides distribution statistics, and
applies temporal smoothing via majority voting.
"""

import logging
from enum import Enum
from dataclasses import dataclass, field
from collections import Counter, deque
from typing import Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class PhaseLabel(Enum):
    BUILD_UP = "build_up"
    MID_BLOCK = "mid_block"
    FINAL_THIRD = "final_third"
    TRANSITION = "transition"
    SET_PIECE = "set_piece"
    UNKNOWN = "unknown"


@dataclass
class PhaseSegment:
    start_frame: int
    end_frame: int
    phase: PhaseLabel
    confidence: float
    metadata: Dict = field(default_factory=dict)


# Detector emits potential_* names. Phase logic also accepts the canonical names.
SET_PIECE_EVENT_TYPES = frozenset({
    "free_kick", "potential_free_kick",
    "corner_kick", "potential_corner",
    "penalty", "potential_penalty",
    "throw_in", "potential_throw_in",
    "goal_kick", "potential_goal_kick",
    "set_piece",
})
_SET_PIECE_EVENT_TYPES = SET_PIECE_EVENT_TYPES

_SMOOTHING_WINDOW = 5


class PhaseSegmenter:
    """Frame-by-frame phase classifier with segment tracking and smoothing."""

    def __init__(
        self,
        field_length: float = 105.0,
        field_width: float = 68.0,
        fps: float = 30.0,
    ) -> None:
        self.field_length = field_length
        self.field_width = field_width
        self.fps = fps

        self._third_def = field_length / 3.0
        self._third_atk = 2.0 * field_length / 3.0

        self._current_phase: PhaseLabel = PhaseLabel.UNKNOWN
        self._phase_start_frame: int = 0
        self._phase_history: deque[PhaseLabel] = deque(maxlen=20)
        self._segments: List[PhaseSegment] = []
        self._frame_count: int = 0

        self._last_ball_position: Optional[np.ndarray] = None
        self._last_ball_timestamp: Optional[float] = None
        self._last_possession_team: Optional[int] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def classify_frame(
        self,
        ball_position: Optional[Tuple[float, float]],
        player_positions: List[Tuple[float, float]],
        team_labels: List[int],
        events: Optional[List[Dict]] = None,
        timestamp: Optional[float] = None,
    ) -> PhaseLabel:
        """Classify the current frame and return the smoothed phase."""
        events = events or []
        raw = self._raw_classify(
            ball_position, player_positions, team_labels, events, timestamp
        )

        self._phase_history.append(raw)
        smoothed = self._majority_vote()

        if smoothed != self._current_phase:
            self._close_segment()
            self._current_phase = smoothed
            self._phase_start_frame = self._frame_count

        if ball_position is not None:
            self._last_ball_position = np.asarray(ball_position, dtype=np.float64)
        if timestamp is not None:
            self._last_ball_timestamp = float(timestamp)

        self._frame_count += 1
        return smoothed

    def get_segments(self) -> List[PhaseSegment]:
        """Return all completed segments plus the current open one."""
        segments = list(self._segments)
        if self._frame_count > 0:
            segments.append(PhaseSegment(
                start_frame=self._phase_start_frame,
                end_frame=self._frame_count - 1,
                phase=self._current_phase,
                confidence=self._segment_confidence(),
                metadata={},
            ))
        return segments

    def get_phase_distribution(self) -> Dict[str, float]:
        """Return the percentage of frames spent in each phase."""
        if self._frame_count == 0:
            return {p.value: 0.0 for p in PhaseLabel}

        counts: Counter[PhaseLabel] = Counter()
        for seg in self.get_segments():
            length = seg.end_frame - seg.start_frame + 1
            counts[seg.phase] += length

        total = sum(counts.values()) or 1
        return {p.value: counts.get(p, 0) / total for p in PhaseLabel}

    def get_current_phase(self) -> PhaseLabel:
        return self._current_phase

    def reset(self) -> None:
        self._current_phase = PhaseLabel.UNKNOWN
        self._phase_start_frame = 0
        self._phase_history.clear()
        self._segments.clear()
        self._frame_count = 0
        self._last_ball_position = None
        self._last_ball_timestamp = None
        self._last_possession_team = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _raw_classify(
        self,
        ball_position: Optional[Tuple[float, float]],
        player_positions: List[Tuple[float, float]],
        team_labels: List[int],
        events: List[Dict],
        timestamp: Optional[float] = None,
    ) -> PhaseLabel:
        event_types = {e.get("type", "") for e in events}
        if event_types & _SET_PIECE_EVENT_TYPES:
            return PhaseLabel.SET_PIECE

        if ball_position is None or len(player_positions) < 2:
            return PhaseLabel.UNKNOWN

        ball = np.asarray(ball_position, dtype=np.float64)
        bx = ball[0]

        positions = np.asarray(player_positions, dtype=np.float64)
        labels = np.asarray(team_labels, dtype=np.int32)

        # Rapid ball displacement -> TRANSITION, measured in m/s when we have time.
        if self._last_ball_position is not None:
            displacement = float(np.linalg.norm(ball - self._last_ball_position))
            if timestamp is not None and self._last_ball_timestamp is not None:
                dt = float(timestamp) - self._last_ball_timestamp
            else:
                dt = 1.0 / self.fps if self.fps else 0.1
            speed = displacement / dt if dt > 1e-3 else 0.0
            if displacement >= 15.0 or (displacement >= 4.0 and speed >= 10.0 and speed <= 40.0):
                return PhaseLabel.TRANSITION

        # Possession change -> TRANSITION
        closest_idx = int(np.argmin(np.linalg.norm(positions - ball, axis=1)))
        possession_team = int(labels[closest_idx])
        if self._last_possession_team is not None and possession_team != self._last_possession_team:
            self._last_possession_team = possession_team
            return PhaseLabel.TRANSITION
        self._last_possession_team = possession_team

        team_masks = {t: labels == t for t in (0, 1)}
        attacking_team = possession_team
        defending_team = 1 - attacking_team

        atk_pos = positions[team_masks[attacking_team]]
        def_pos = positions[team_masks[defending_team]]

        # Team centroids
        atk_centroid_x = float(np.mean(atk_pos[:, 0])) if len(atk_pos) > 0 else bx
        def_centroid_x = float(np.mean(def_pos[:, 0])) if len(def_pos) > 0 else bx

        # Defensive line height: avg x of deepest 4 defenders
        if len(def_pos) >= 4:
            sorted_x = np.sort(def_pos[:, 0])
            def_line_height = float(np.mean(sorted_x[:4]))
        elif len(def_pos) > 0:
            def_line_height = float(np.mean(def_pos[:, 0]))
        else:
            def_line_height = self.field_length / 2.0

        # Ball zone checks
        ball_in_def_third = bx < self._third_def
        ball_in_mid_third = self._third_def <= bx <= self._third_atk
        ball_in_atk_third = bx > self._third_atk

        # Final-third: ball in attacking third OR >50% of attacking players there
        if len(atk_pos) > 0:
            atk_in_final = float(np.sum(atk_pos[:, 0] > self._third_atk)) / len(atk_pos)
        else:
            atk_in_final = 0.0

        if ball_in_atk_third or atk_in_final > 0.5:
            return PhaseLabel.FINAL_THIRD

        # Build-up: ball in defensive third, forward velocity implied, compact width
        if ball_in_def_third and len(atk_pos) > 0:
            team_spread = float(np.ptp(atk_pos[:, 1])) if len(atk_pos) > 1 else 0.0
            forward_tendency = atk_centroid_x > bx
            if forward_tendency and team_spread < 40.0:
                return PhaseLabel.BUILD_UP

        # Mid-block: ball in middle third, both teams compact
        if ball_in_mid_third:
            atk_spread = float(np.ptp(atk_pos[:, 1])) if len(atk_pos) > 1 else 0.0
            def_spread = float(np.ptp(def_pos[:, 1])) if len(def_pos) > 1 else 0.0
            if atk_spread < 30.0 and def_spread < 30.0:
                return PhaseLabel.MID_BLOCK

        return PhaseLabel.MID_BLOCK

    def _majority_vote(self) -> PhaseLabel:
        """Majority vote over the last ``_SMOOTHING_WINDOW`` raw classifications."""
        window = list(self._phase_history)[-_SMOOTHING_WINDOW:]
        if not window:
            return PhaseLabel.UNKNOWN
        counter = Counter(window)
        return counter.most_common(1)[0][0]

    def _close_segment(self) -> None:
        """Close the current segment and append it to ``_segments``."""
        if self._frame_count == 0:
            return
        end = max(self._frame_count - 1, self._phase_start_frame)
        self._segments.append(PhaseSegment(
            start_frame=self._phase_start_frame,
            end_frame=end,
            phase=self._current_phase,
            confidence=self._segment_confidence(),
            metadata={},
        ))

    def _segment_confidence(self) -> float:
        """Confidence based on how dominant the current phase is in the history window."""
        window = list(self._phase_history)[-_SMOOTHING_WINDOW:]
        if not window:
            return 0.0
        counter = Counter(window)
        dominant_count = counter.most_common(1)[0][1]
        return dominant_count / len(window)
