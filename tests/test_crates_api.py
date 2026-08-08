from pathlib import Path

from fastapi.testclient import TestClient

from dj_library.adapters.inbound.http.app import create_app
from dj_library.application.use_cases.imports import RunImportJob
from dj_library.application.use_cases.sources import CreateSource
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings
from dj_library.domain.enums import SourceKind


def _client_with_track(tmp_path: Path) -> tuple[TestClient, int]:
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
    track_id = client.get("/api/v1/tracks").json()["items"][0]["id"]
    return client, track_id


def test_crates_crud_and_set_from_crate(tmp_path: Path):
    client, track_id = _client_with_track(tmp_path)

    create = client.post(
        "/api/v1/crates",
        json={"name": "House dig", "genre": "house", "bpm_min": 120, "bpm_max": 130},
    )
    assert create.status_code == 201
    crate_id = create.json()["id"]

    listed = client.get("/api/v1/crates")
    assert listed.status_code == 200
    assert any(item["id"] == crate_id for item in listed.json())

    add = client.post(
        f"/api/v1/crates/{crate_id}/tracks",
        json={"track_id": track_id},
    )
    assert add.status_code == 200
    assert len(add.json()["tracks"]) == 1

    set_resp = client.post(f"/api/v1/crates/{crate_id}/create-set", json={"name": "Friday set"})
    assert set_resp.status_code == 201
    playlist = set_resp.json()
    assert playlist["crate_id"] == crate_id
    assert playlist["name"] == "Friday set"

    sets_list = client.get("/api/v1/sets")
    assert sets_list.status_code == 200
    assert any(item["id"] == playlist["id"] for item in sets_list.json())

    remove = client.delete(f"/api/v1/crates/{crate_id}/tracks/{track_id}")
    assert remove.status_code == 200
    assert remove.json()["tracks"] == []

    delete = client.delete(f"/api/v1/crates/{crate_id}")
    assert delete.status_code == 204


def test_crate_matching_tracks_endpoint(tmp_path: Path):
    client, _ = _client_with_track(tmp_path)
    create = client.post(
        "/api/v1/crates",
        json={"name": "Wide", "bpm_min": 1, "bpm_max": 300},
    )
    crate_id = create.json()["id"]
    preview = client.get(f"/api/v1/crates/{crate_id}/matching-tracks")
    assert preview.status_code == 200
    assert isinstance(preview.json(), list)


def test_dig_and_sets_route_aliases(tmp_path: Path):
    client, track_id = _client_with_track(tmp_path)

    gems = client.get("/api/v1/dig/hidden-gems")
    assert gems.status_code == 200

    stale = client.get("/api/v1/dig/stale")
    assert stale.status_code == 200

    deprecated = client.get("/api/v1/crates/hidden-gems")
    assert deprecated.status_code == 200

    crate_a = client.post(
        "/api/v1/crates",
        json={"name": "Warm", "bpm_min": 120, "bpm_max": 125, "energy_focus": "low"},
    ).json()
    crate_b = client.post(
        "/api/v1/crates",
        json={"name": "Peak", "bpm_min": 128, "bpm_max": 135, "energy_focus": "high"},
    ).json()

    multi = client.post(
        "/api/v1/sets/from-crates",
        json={"name": "Multi crate set", "crate_ids": [crate_a["id"], crate_b["id"]]},
    )
    assert multi.status_code == 201
    playlist = multi.json()
    assert playlist["crate_ids"] == [crate_a["id"], crate_b["id"]]

    pool = client.get(f"/api/v1/sets/{playlist['id']}/crate-pool")
    assert pool.status_code == 200
    assert set(pool.json()["crate_ids"]) == {crate_a["id"], crate_b["id"]}

    playlist = client.post("/api/v1/sets", json={"name": "Alias set"}).json()
    client.post(f"/api/v1/sets/{playlist['id']}/tracks", json={"track_id": track_id})

    health = client.get(f"/api/v1/sets/{playlist['id']}/health")
    assert health.status_code == 200
    body = health.json()
    assert body["playlist_id"] == playlist["id"]
    assert "bpm_spread" in body

    suggestions = client.get(f"/api/v1/dig/sets/{playlist['id']}/suggestions")
    assert suggestions.status_code == 200
