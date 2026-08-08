from pathlib import Path

from fastapi.testclient import TestClient

from dj_library.adapters.inbound.http.app import create_app
from dj_library.application.use_cases.imports import RunImportJob
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings


def test_frontend_api_ports_and_import_flow(tmp_path: Path):
    music = tmp_path / "music"
    music.mkdir()
    (music / "track.mp3").write_bytes(b"not-real-audio")
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        analyzer="basic",
        auto_create_schema=True,
        cors_origins="http://localhost:5173",
    )
    client = TestClient(create_app(build_container(settings)))

    source_response = client.post(
        "/api/v1/sources",
        json={
            "name": "Test folder",
            "kind": "local_folder",
            "location": str(music),
            "config": {"recursive": True},
        },
    )
    assert source_response.status_code == 201
    source_id = source_response.json()["id"]

    patch_response = client.patch(
        f"/api/v1/sources/{source_id}",
        json={"enabled": False},
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["enabled"] is False
    client.patch(f"/api/v1/sources/{source_id}", json={"enabled": True})

    job_response = client.post(
        "/api/v1/import-jobs",
        json={"source_id": source_id, "analyze": False, "batch_size": 10},
    )
    assert job_response.status_code == 202
    assert job_response.json()["status"] == "queued"

    adapters = client.get("/api/v1/adapters")
    assert adapters.status_code == 200
    assert "rekordbox_xml" in adapters.json()["exporters"]
    assert "rekordbox_xml" in adapters.json()["sources"]


def test_export_and_download(tmp_path: Path):
    music = tmp_path / "music"
    music.mkdir()
    (music / "track.mp3").write_bytes(b"not-real-audio")
    export_dir = tmp_path / "exports"
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        analyzer="basic",
        auto_create_schema=True,
        export_dir=str(export_dir),
    )
    client = TestClient(create_app(build_container(settings)))

    source_response = client.post(
        "/api/v1/sources",
        json={
            "name": "Test folder",
            "kind": "local_folder",
            "location": str(music),
            "config": {"recursive": True},
        },
    )
    source_id = source_response.json()["id"]
    client.post("/api/v1/import-jobs", json={"source_id": source_id, "analyze": False})
    container = build_container(settings)
    jobs = client.get("/api/v1/import-jobs").json()
    RunImportJob(
        uow_factory=container.uow_factory,
        source_registry=container.source_registry,
        analyzer_registry=container.analyzer_registry,
        content_hasher=container.content_hasher,
        analyzer_name=container.settings.analyzer,
    ).execute(jobs[0]["id"])

    export_response = client.post(
        "/api/v1/exports",
        json={"format": "rekordbox_xml", "destination": "test-export.xml"},
    )
    assert export_response.status_code == 200
    filename = "test-export.xml"
    download = client.get(f"/api/v1/exports/download/{filename}")
    assert download.status_code == 200
    assert "DJ_PLAYLISTS" in download.text

    bad_download = client.get("/api/v1/exports/download/../secrets")
    assert bad_download.status_code in {400, 404}
