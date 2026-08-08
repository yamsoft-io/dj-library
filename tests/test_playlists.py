from pathlib import Path

from fastapi.testclient import TestClient

from dj_library.adapters.inbound.http.app import create_app
from dj_library.application.use_cases.imports import RunImportJob
from dj_library.application.use_cases.sources import CreateSource
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings
from dj_library.domain.enums import SourceKind


def test_playlist_crud_and_export(tmp_path: Path):
    music = tmp_path / "music"
    music.mkdir()
    (music / "track.mp3").write_bytes(b"audio-bytes")
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        analyzer="basic",
        auto_create_schema=True,
        export_dir=str(tmp_path / "exports"),
    )
    container = build_container(settings)
    client = TestClient(create_app(container))

    source = CreateSource(container.uow_factory).execute(
        name="Lib",
        kind=SourceKind.LOCAL_FOLDER,
        location=str(music),
        config={"recursive": True},
    )
    job = client.post(
        "/api/v1/import-jobs",
        json={"source_id": source.id, "analyze": False},
    ).json()
    RunImportJob(
        uow_factory=container.uow_factory,
        source_registry=container.source_registry,
        analyzer_registry=container.analyzer_registry,
        content_hasher=container.content_hasher,
        analyzer_name="basic",
    ).execute(job["id"])

    create = client.post(
        "/api/v1/playlists",
        json={"name": "Miami Bass", "description": "test set"},
    )
    assert create.status_code == 201
    playlist_id = create.json()["id"]

    tracks = client.get("/api/v1/tracks").json()["items"]
    track_id = tracks[0]["id"]
    add = client.post(
        f"/api/v1/playlists/{playlist_id}/tracks",
        json={"track_id": track_id},
    )
    assert add.status_code == 200
    assert len(add.json()["tracks"]) == 1

    share = client.post(f"/api/v1/playlists/{playlist_id}/share")
    assert share.status_code == 200
    token = share.json()["share_token"]
    assert token

    shared = client.get(f"/api/v1/shared/{token}")
    assert shared.status_code == 200
    assert shared.json()["name"] == "Miami Bass"
    assert len(shared.json()["tracks"]) == 1

    export = client.post(
        "/api/v1/exports",
        json={
            "format": "rekordbox_xml",
            "destination": "set-export.xml",
            "playlist_id": playlist_id,
        },
    )
    assert export.status_code == 200
    download = client.get("/api/v1/exports/download/set-export.xml")
    assert download.status_code == 200
    assert "DJ_PLAYLISTS" in download.text
