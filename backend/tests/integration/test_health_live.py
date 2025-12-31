import os

import pytest
import requests


BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")


@pytest.mark.docker
def test_health_live_endpoint() -> None:
    """Integration test that hits the running backend container."""
    response = requests.get(f"{BASE_URL}/api/health", timeout=5)
    response.raise_for_status()
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "backend"
