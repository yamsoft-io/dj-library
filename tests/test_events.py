from pathlib import Path

from fastapi.testclient import TestClient

from dj_library.adapters.inbound.http.app import create_app
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings


def test_events_and_templates(tmp_path: Path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        analyzer="basic",
        auto_create_schema=True,
        require_auth=True,
    )
    client = TestClient(create_app(build_container(settings)))

    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "planner@test.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    template = client.post(
        "/api/v1/set-templates",
        headers=headers,
        json={
            "name": "2hr wedding reception",
            "duration_minutes": 120,
            "target_track_count": 40,
        },
    )
    assert template.status_code == 201
    template_id = template.json()["id"]

    from_set = client.post(f"/api/v1/set-templates/{template_id}/create-set", headers=headers)
    assert from_set.status_code == 200
    playlist_id = from_set.json()["playlist_id"]

    suggestions = client.get(
        f"/api/v1/set-templates/{template_id}/suggestions",
        headers=headers,
    )
    assert suggestions.status_code == 200

    event = client.post(
        "/api/v1/events",
        headers=headers,
        json={
            "name": "Smith Wedding",
            "venue": "Grand Hall",
            "duration_minutes": 120,
            "template_id": template_id,
            "playlist_id": playlist_id,
        },
    )
    assert event.status_code == 201
    assert event.json()["playlist_id"] == playlist_id

    events = client.get("/api/v1/events", headers=headers).json()
    assert len(events) == 1
    assert events[0]["name"] == "Smith Wedding"
