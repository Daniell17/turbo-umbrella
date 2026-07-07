"""Integration test for POST /analyze flow."""
import io
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app

FAKE_MP4 = b"\x00\x00\x00\x20ftypisom\x00\x00\x02\x00isomiso2mp41" + b"\x00" * 64


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def mock_analysis_service():
    with patch("backend.api.routers.analysis.analysis_service") as mock:
        mock.start_analysis = AsyncMock(return_value="test-analysis-id")
        mock.process_video = AsyncMock()
        yield mock


def test_analyze_returns_202_with_analysis_id(client, mock_analysis_service, tmp_path):
    with patch("backend.api.routers.analysis.UPLOAD_DIR", tmp_path):
        response = client.post(
            "/analyze",
            files={"video": ("clip.mp4", io.BytesIO(FAKE_MP4), "video/mp4")},
        )

    assert response.status_code == 202
    body = response.json()
    assert "analysis_id" in body
    assert body["analysis_id"]
    assert "message" in body
    mock_analysis_service.start_analysis.assert_awaited_once()
