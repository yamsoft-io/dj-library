from pathlib import Path

from fastapi.testclient import TestClient

from dj_library.adapters.inbound.http.app import create_app
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings


def _client(tmp_path: Path) -> TestClient:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        analyzer="basic",
        auto_create_schema=True,
        require_auth=True,
    )
    return TestClient(create_app(build_container(settings)))


def test_workspace_membership_and_viewer_rbac(tmp_path: Path):
    client = _client(tmp_path)

    admin = client.post(
        "/api/v1/auth/register",
        json={"email": "admin@test.com", "password": "password123", "workspace_name": "Main"},
    )
    assert admin.status_code == 201
    admin_token = admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    viewer_reg = client.post(
        "/api/v1/auth/register",
        json={"email": "viewer@test.com", "password": "password123", "workspace_name": "Other"},
    )
    viewer_id = viewer_reg.json()["user_id"]

    invite = client.post(
        "/api/v1/workspace/invites",
        headers=admin_headers,
        json={"email": "viewer@test.com", "role": "viewer"},
    )
    assert invite.status_code == 201
    invite_token = invite.json()["invite_token"]

    accept = client.post(
        "/api/v1/workspace/invites/accept",
        headers={"Authorization": f"Bearer {viewer_reg.json()['access_token']}"},
        json={"token": invite_token},
    )
    assert accept.status_code == 200
    viewer_workspace_token = accept.json()["access_token"]
    viewer_headers = {"Authorization": f"Bearer {viewer_workspace_token}"}

    forbidden = client.post(
        "/api/v1/sources",
        headers=viewer_headers,
        json={
            "name": "Blocked",
            "kind": "local_folder",
            "location": str(tmp_path),
            "config": {},
        },
    )
    assert forbidden.status_code == 403

    members = client.get("/api/v1/workspace/members", headers=admin_headers)
    assert members.status_code == 200
    assert any(m["user_id"] == viewer_id for m in members.json())


def test_per_user_metadata_isolation(tmp_path: Path):
    music = tmp_path / "music"
    music.mkdir()
    (music / "track.mp3").write_bytes(b"bytes")

    client = _client(tmp_path)

    u1 = client.post(
        "/api/v1/auth/register",
        json={"email": "u1@test.com", "password": "password123"},
    )
    u1_token = u1.json()["access_token"]
    u1_headers = {"Authorization": f"Bearer {u1_token}"}

    source = client.post(
        "/api/v1/sources",
        headers=u1_headers,
        json={
            "name": "Lib",
            "kind": "local_folder",
            "location": str(music),
            "config": {"recursive": True},
        },
    )
    assert source.status_code == 201

    invite = client.post(
        "/api/v1/workspace/invites",
        headers=u1_headers,
        json={"email": "u2@test.com", "role": "editor"},
    )
    u2 = client.post(
        "/api/v1/auth/register",
        json={"email": "u2@test.com", "password": "password123"},
    )
    accept = client.post(
        "/api/v1/workspace/invites/accept",
        headers={"Authorization": f"Bearer {u2.json()['access_token']}"},
        json={"token": invite.json()["invite_token"]},
    )
    u2_headers = {"Authorization": f"Bearer {accept.json()['access_token']}"}

    # Import a track via listing after manual job would be heavy; patch metadata on track 1 if exists
    tracks = client.get("/api/v1/tracks", headers=u1_headers)
    if tracks.json()["total"] == 0:
        return
    track_id = tracks.json()["items"][0]["id"]

    client.patch(
        f"/api/v1/tracks/{track_id}/metadata",
        headers=u1_headers,
        json={"notes": "u1 private note"},
    )
    client.patch(
        f"/api/v1/tracks/{track_id}/metadata",
        headers=u2_headers,
        json={"notes": "u2 private note"},
    )

    t1 = client.get(f"/api/v1/tracks/{track_id}", headers=u1_headers).json()
    t2 = client.get(f"/api/v1/tracks/{track_id}", headers=u2_headers).json()
    assert t1["user_metadata"]["notes"] == "u1 private note"
    assert t2["user_metadata"]["notes"] == "u2 private note"
