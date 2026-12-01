"""Phase 1 pipeline fixes: time base, tracking, teams, formation, events, pitch quad."""
import numpy as np
import cv2
import pytest

from backend.api.services.analysis import (
    AnalysisService,
    estimate_pixels_per_meter,
    resolve_video_fps,
)
from backend.core.analysis.basic_analysis import _compute_possession
from backend.core.analysis.field.strategies import quadrilateral_from_polygon
from backend.core.analysis.field_analyzer import FieldAnalyzer
from backend.core.analysis.formation_analyzer import FormationAnalyzer
from backend.core.analysis.phase_segmentation import PhaseLabel, PhaseSegmenter
from backend.core.analysis.tactical_analyzer import TacticalAnalyzer
from backend.core.analysis.tactical_events import TacticalEventDetector
from backend.core.analysis.teams import canonical_team
from backend.core.detection.detector import BallMotionModel
from backend.core.tracking.tracker import PlayerTracker, extract_jersey_lab


class _Capture:
    def __init__(self, fps):
        self._fps = fps

    def get(self, _prop):
        return self._fps


class _ExplodingField:
    def pixel_to_field_coords(self, _point):
        raise AssertionError("pitch metres were projected a second time")


def _row(x, ys):
    return [(float(x), float(y)) for y in ys]


YS4 = [10.0, 24.0, 40.0, 56.0]
YS3 = [16.0, 34.0, 52.0]
YS2 = [22.0, 46.0]
YS5 = [8.0, 20.0, 34.0, 48.0, 60.0]


def test_resolve_video_fps_fallback_and_real_value():
    assert resolve_video_fps(_Capture(0)) == 30.0
    assert resolve_video_fps(_Capture(float("nan"))) == 30.0
    assert resolve_video_fps(_Capture(500)) == 30.0
    assert resolve_video_fps(_Capture(25)) == 25.0
    assert resolve_video_fps(None) == 30.0


def test_analyze_frame_timestamp_uses_real_fps():
    analyzer = TacticalAnalyzer(FieldAnalyzer(), FormationAnalyzer(), TacticalEventDetector())
    players = [(10.0, 10.0), (12.0, 12.0), (80.0, 10.0), (82.0, 12.0)]
    result = analyzer.analyze_frame(None, players, None, frame_number=50, fps=25.0)
    assert result["timestamp"] == pytest.approx(2.0)


def test_pipelines_do_not_share_tracker_state():
    service = AnalysisService()
    if not service.modules_available or service._weight_detector is None:
        pytest.skip("analysis modules failed to import")
    first = service._new_pipeline()
    second = service._new_pipeline()
    assert first.tracker is not second.tracker
    assert first.event_detector is not second.event_detector
    assert first.formation_analyzer is not second.formation_analyzer
    assert first.field_analyzer is not second.field_analyzer
    assert first.detector is not second.detector
    assert first.detector.model is second.detector.model


def test_ball_coast_and_step_clamp():
    ball = BallMotionModel(max_coast=3, max_step_px=40.0)
    ball.observe((0, 0, 10, 10))
    ball.observe((20, 0, 10, 10))
    coast = ball.coast()
    assert coast is not None
    assert abs((coast[0] + 5) - ball.last_center[0]) < 2

    before = ball.last_center[0]
    jumped = ball.observe((500, 0, 10, 10))
    center_x = jumped[0] + jumped[2] / 2.0
    assert center_x <= before + 40.0 + 1.0
    assert ball.coast() is not None
    assert ball.coast() is not None
    assert ball.coast() is not None
    assert ball.coast() is None


def test_association_uses_predicted_position_and_hides_ghosts():
    tracker = PlayerTracker(output_smoothing_alpha=0.0)
    frame = np.zeros((120, 500, 3), dtype=np.uint8)
    tracker.init_trackers(frame, [(0, 0, 20, 40)])
    assert tracker.iter_publishable() == []

    obj = next(iter(tracker.tracked_objects.values()))
    tracker._predict_tracks()
    obj.predicted_position = (400.0, 20.0)
    obj.center = (10.0, 20.0)
    cost, _ = tracker._calculate_cost_matrix_with_distances([(390, 0, 20, 40), (0, 0, 20, 40)])
    assert cost[0, 0] < cost[1, 0]

    obj.hits = tracker.min_hits
    obj.time_since_update = 0
    assert len(tracker.iter_publishable()) == 1
    obj.time_since_update = tracker.max_output_coast + 1
    assert tracker.iter_publishable() == []


def test_player_step_clamped_at_12_metres_per_second():
    tracker = PlayerTracker(output_smoothing_alpha=0.0)
    tracker.configure_kinematics(fps=10.0, frame_stride=1, pixels_per_meter=10.0)
    frame = np.zeros((200, 2000, 3), dtype=np.uint8)
    tracker.init_trackers(frame, [(0, 0, 10, 10)])
    # 80 px is inside the association gate and is 80 m/s at this scale.
    tracker.update(frame, [(80, 0, 10, 10)])
    obj = tracker.tracked_objects[0]
    # 12 m/s * 0.1 s * 10 px/m = 12 px beyond the previous center (5).
    assert obj.hits == 2
    assert 5.0 < obj.center[0] < 30.0


def test_jersey_lab_ignores_grass_and_labels_stay_locked():
    red = np.zeros((80, 40, 3), dtype=np.uint8)
    red[:] = (0, 0, 220)
    grass = np.zeros((80, 40, 3), dtype=np.uint8)
    grass[:] = (0, 180, 0)
    mixed = red.copy()
    mixed[50:] = (0, 180, 0)
    red_feat = extract_jersey_lab(red, (0, 0, 40, 80))
    grass_feat = extract_jersey_lab(grass, (0, 0, 40, 80))
    mixed_feat = extract_jersey_lab(mixed, (0, 0, 40, 80))
    assert red_feat is not None and grass_feat is not None and mixed_feat is not None
    assert red_feat[0] > grass_feat[0] + 15
    assert abs(float(mixed_feat[0]) - float(red_feat[0])) < abs(float(mixed_feat[0]) - float(grass_feat[0]))

    frame = np.zeros((220, 420, 3), dtype=np.uint8)
    tracker = PlayerTracker()
    boxes = []
    for index, x in enumerate((20, 70, 120, 170)):
        boxes.append((x, 30, 36, 90))
        cv2.rectangle(frame, (x, 30), (x + 36, 120), (0, 0, 210), -1)
    for x in (230, 280, 330, 370):
        boxes.append((x, 30, 36, 90))
        cv2.rectangle(frame, (x, 30), (x + 36, 120), (210, 40, 0), -1)
    tracker.init_trackers(frame, boxes)
    tracker.assign_teams(frame)
    first = [tracker.tracked_objects[i].team_id for i in range(8)]
    assert None not in first
    assert len(set(first[:4])) == 1
    assert len(set(first[4:])) == 1
    assert first[0] != first[4]
    tracker.assign_teams(frame)
    second = [tracker.tracked_objects[i].team_id for i in range(8)]
    assert second == first


def test_formation_keeps_depth_order_and_does_not_reproject():
    analyzer = FormationAnalyzer()
    team1 = (
        _row(16, YS4) + _row(30, YS2) + _row(46, YS3) + _row(62, [34.0])
    )
    team2 = _row(70, YS2) + _row(84, YS4) + _row(98, YS4)
    labels = [0] * len(team1) + [1] * len(team2)
    result = analyzer.detect_formation(
        team1 + team2,
        _ExplodingField(),
        jersey_color_labels=labels,
        timestamp=1.0,
        positions_are_pixels=False,
    )
    assert result["team1"] == "4-2-3-1"
    assert result["team2"] == "4-4-2"

    four_three_three = analyzer._analyze_team_formation_advanced(
        _row(18, YS4) + _row(36, YS3) + _row(54, YS3), "team1", 0.0, True
    )
    three_four_three = analyzer._analyze_team_formation_advanced(
        _row(18, YS3) + _row(36, YS4) + _row(54, YS3), "team1", 0.0, True
    )
    assert four_three_three.formation == "4-3-3"
    assert three_four_three.formation == "3-4-3"
    assert four_three_three.line_counts == [4, 3, 3]
    assert three_four_three.line_counts == [3, 4, 3]

    five_three_two = analyzer._analyze_team_formation_advanced(
        _row(18, YS5) + _row(38, YS3) + _row(58, YS2), "team1", 0.0, True
    )
    three_five_two = analyzer._analyze_team_formation_advanced(
        _row(18, YS3) + _row(38, YS5) + _row(58, YS2), "team1", 0.0, True
    )
    assert five_three_two.formation == "5-3-2"
    assert three_five_two.formation == "3-5-2"


def test_lone_striker_stays_split_and_goalkeeper_joins_the_back_line():
    analyzer = FormationAnalyzer()
    striker = analyzer._analyze_team_formation_advanced(
        _row(20, YS4) + _row(34, YS4) + _row(55, [34.0]), "team1", 0.0, True
    )
    assert striker.line_counts[-1] == 1
    assert striker.line_counts[0] == 4

    with_keeper = analyzer._analyze_team_formation_advanced(
        _row(10, [34.0]) + _row(16, YS4) + _row(32, YS4) + _row(48, YS2),
        "team1",
        0.0,
        True,
    )
    assert with_keeper.line_counts[0] == 5
    assert with_keeper.line_counts[-1] == 2


def test_possession_names_and_hysteresis():
    detector = TacticalEventDetector()
    players = [(20.0, 34.0), (24.0, 20.0), (80.0, 34.0), (84.0, 20.0)]
    labels = [0, 0, 1, 1]

    def frame(ball, index):
        return detector.detect_events({
            "player_positions": players,
            "ball_position": ball,
            "timestamp": index * 0.1,
            "frame_number": index,
            "team_labels": labels,
        })

    changes = []
    for i in range(3):
        changes.extend(ev for ev in frame((21.0, 34.0), i) if ev["type"] == "possession_change")
    assert len(changes) == 1
    assert changes[0]["team"] == "team1"

    flickers = []
    for i in range(3, 5):
        flickers.extend(ev for ev in frame((81.0, 34.0), i) if ev["type"] == "possession_change")
    assert flickers == []

    committed = []
    for i in range(5, 8):
        committed.extend(ev for ev in frame((81.0, 34.0), i) if ev["type"] == "possession_change")
    assert len(committed) == 1
    assert committed[0]["team"] == "team2"

    class _Result:
        def __init__(self, events):
            self.events = events

    summary = _compute_possession([
        _Result([{"type": "possession_change", "team": "team_0"}]),
        _Result([{"type": "possession_change", "team": "team1"}]),
        _Result([{"type": "possession_change", "team": "home"}]),
        _Result([{"type": "possession_change", "team": "team2"}]),
    ])
    assert summary["team1"] == 75.0
    assert summary["team2"] == 25.0
    assert canonical_team("team_0") == "team1"


def test_high_regain_is_not_always_true_and_set_piece_names_match():
    detector = TacticalEventDetector()
    detector.possession_team = "team1"
    detector._prev_possession_team = "team2"
    missed = detector._detect_high_regain({
        "ball_position": (90.0, 34.0),
        "timestamp": 1.0,
    })
    assert missed is None

    detector.team_centers["team1"] = (30.0, 34.0)
    gained = detector._detect_high_regain({
        "ball_position": (90.0, 34.0),
        "timestamp": 1.0,
    })
    assert gained is not None
    assert gained["type"] == "high_regain"

    analyzer = TacticalAnalyzer(None, None, None)
    players = [(20.0, 10.0)] * 4 + [(80.0, 10.0)] * 4
    labels = [0] * 4 + [1] * 4
    phase = analyzer._detect_tactical_phase(
        [{"type": "potential_corner"}], (100.0, 2.0), players, labels
    )
    assert phase == "set_piece"
    phase_fk = analyzer._detect_tactical_phase(
        [{"type": "potential_free_kick"}], (70.0, 34.0), players, labels
    )
    assert phase_fk == "set_piece"

    segmenter = PhaseSegmenter()
    assert segmenter.classify_frame(
        (10.0, 10.0), [(1.0, 1.0), (2.0, 2.0)], [0, 1],
        events=[{"type": "potential_free_kick"}],
    ) == PhaseLabel.SET_PIECE


def test_counter_and_build_up_use_metres_per_second():
    detector = TacticalEventDetector()
    players = [(i * 3.0, 30.0) for i in range(6)] + [(70.0, 20.0), (78.0, 40.0)]
    # 18 m in 1.5 s = 12 m/s, starting in the defensive half, two players ahead.
    for i in range(6):
        x = 30.0 + i * 3.6
        detector.detect_events({
            "player_positions": players,
            "ball_position": (x, 34.0),
            "timestamp": i * 0.3,
            "frame_number": i,
            "team_labels": [0] * 6 + [1, 1],
        })
    counters = [ev for ev in detector.event_history if ev["type"] == "counter_attack"]
    assert counters
    assert counters[-1]["metadata"]["forward_speed_mps"] == pytest.approx(12.0, abs=0.5)

    slow = TacticalEventDetector()
    for i in range(12):
        slow.detect_events({
            "player_positions": [(20.0, 34.0)] * 6,
            "ball_position": (18.0 + i * 0.4, 34.0),
            "timestamp": i * 0.2,
            "frame_number": i,
            "team_labels": [0] * 6,
        })
    build = [ev for ev in slow.event_history if ev["type"] == "build_up_play"]
    assert build
    assert build[-1]["metadata"]["avg_ball_movement"] < 6.0


def test_polygon_with_extra_vertices_becomes_a_quad_and_sanity_gate_holds():
    polygon = np.array([
        [0, 0], [50, 0], [100, 0], [100, 30], [100, 60], [0, 60]
    ], dtype=np.float32)
    quad = quadrilateral_from_polygon(polygon)
    assert quad.shape == (4, 2)
    expected = {(0, 0), (100, 0), (100, 60), (0, 60)}
    got = {(int(round(x)), int(round(y))) for x, y in quad}
    assert got == expected

    analyzer = FieldAnalyzer()
    sane = quadrilateral_from_polygon(np.array([
        [200, 80], [800, 90], [780, 500], [220, 520]
    ], dtype=np.float32))
    assert analyzer._homography_is_sane(sane, (600, 1000, 3))
    tiny = quadrilateral_from_polygon(np.array([
        [0, 0], [10, 0], [10, 8], [0, 8]
    ], dtype=np.float32))
    assert not analyzer._homography_is_sane(tiny, (600, 1000, 3))

    analyzer.field_corners = sane
    analyzer._accepted_at = 0.0
    analyzer._signature_ref = np.zeros((32, 32), dtype=np.float32)
    quiet = np.zeros((64, 80, 3), dtype=np.uint8)
    assert analyzer._should_refresh(quiet, 0.2) is False
    assert analyzer._should_refresh(quiet, 3.0) is True
    bright = np.full((64, 80, 3), 255, dtype=np.uint8)
    analyzer._accepted_at = 10.0
    assert analyzer._should_refresh(bright, 10.2) is True


def test_linear_scale_fallback_pixels_per_meter():
    assert estimate_pixels_per_meter(None, 1050, 680) == pytest.approx(10.0)
