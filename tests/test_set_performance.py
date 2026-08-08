from pathlib import Path

from fastapi.testclient import TestClient

from dj_library.adapters.inbound.http.app import create_app
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings


def _auth_client(tmp_path: Path) -> tuple[TestClient, dict]:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        analyzer="basic",
        auto_create_schema=True,
        require_auth=True,
    )
    client = TestClient(create_app(build_container(settings)))
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "dj@test.com", "password": "password123"},
    )
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    return client, headers


def test_record_performance_and_analytics(tmp_path: Path):
    client, headers = _auth_client(tmp_path)

    playlist = client.post(
        "/api/v1/playlists",
        headers=headers,
        json={"name": "Friday Fabric"},
    ).json()

    analytics_before = client.get("/api/v1/analytics/crowd", headers=headers).json()
    assert analytics_before["total_performances"] == 0

    perf = client.post(
        f"/api/v1/playlists/{playlist['id']}/performances",
        headers=headers,
        json={
            "event_name": "Fabric Room 1",
            "tracks": [
                {"track_id": 1, "position": 0, "crowd_response": "fire"},
                {"track_id": 2, "position": 1, "crowd_response": "skip"},
            ],
        },
    )
    assert perf.status_code == 201
    assert perf.json()["playlist_id"] == playlist["id"]

    analytics = client.get("/api/v1/analytics/crowd", headers=headers).json()
    assert analytics["total_performances"] == 1
    assert analytics["response_counts"]["fire"] >= 1


def test_create_playlist_version(tmp_path: Path):
    client, headers = _auth_client(tmp_path)

    playlist = client.post(
        "/api/v1/playlists",
        headers=headers,
        json={"name": "Warm-up Set"},
    ).json()

    version = client.post(
        f"/api/v1/playlists/{playlist['id']}/versions",
        headers=headers,
        json={"version_label": "Warm-up Set v2"},
    )
    assert version.status_code == 200
    body = version.json()
    assert body["version_number"] == 2
    assert body["parent_playlist_id"] == playlist["id"]
