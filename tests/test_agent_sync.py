from pathlib import Path

from fastapi.testclient import TestClient

from dj_library.adapters.inbound.http.app import create_app
from dj_library.adapters.outbound.sources.itunes_xml import ItunesXmlSourceReader
from dj_library.application.use_cases.agent_sync import SyncDesktopTracks, device_track_uri
from dj_library.application.use_cases.agent_sync import (
    DesktopAnalysisPayload,
    DesktopSyncTrackPayload,
)
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind


def _client(tmp_path: Path) -> TestClient:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        analyzer="basic",
        auto_create_schema=True,
        require_auth=True,
    )
    return TestClient(create_app(build_container(settings)))


def test_device_track_uri_is_stable():
    uri = device_track_uri("device-1", "sha256:abcdef0123456789abcdef")
    assert uri == "device:device-1:abcdef0123456789"


def test_itunes_xml_reader_skips_streaming_tracks(tmp_path: Path):
    fixture = Path(__file__).parent / "fixtures" / "itunes_library.xml"
    source = LibrarySource(
        name="iTunes",
        kind=SourceKind.ITUNES_XML,
        location=str(fixture),
    )
    tracks = list(ItunesXmlSourceReader().discover(source))
    assert len(tracks) == 1
    track = tracks[0]
    assert track.title == "Test Track"
    assert track.artist == "Test Artist"
    assert track.bpm == 128.0
    assert track.duration_seconds == 180.0
    assert track.source_fingerprint == "itunes:ABC123DEF456"


def test_agent_sync_endpoint_creates_tracks(tmp_path: Path):
    client = _client(tmp_path)
    register = client.post(
        "/api/v1/auth/register",
        json={"email": "agent@test.com", "password": "password123"},
    )
    token = register.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    response = client.post(
        "/api/v1/agent/sync",
        headers=headers,
        json={
            "device_id": "desktop-test-1",
            "device_name": "Test Laptop",
            "source_name": "/Users/test/Music",
            "tracks": [
                {
                    "content_hash": "abc123",
                    "local_path": "/Users/test/Music/track-one.mp3",
                    "title": "Track One",
                    "artist": "Artist One",
                    "analysis": {
                        "pipeline": "desktop-librosa",
                        "pipeline_version": "1.0",
                        "bpm": 126.0,
                        "musical_key": "8A",
                        "energy": 0.8,
                    },
                }
            ],
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["inserted"] == 1
    assert payload["failed"] == 0

    sources = client.get("/api/v1/sources", headers=headers).json()
    assert any(source["kind"] == "desktop_agent" for source in sources)

    tracks = client.get("/api/v1/tracks", headers=headers).json()
    assert tracks["total"] == 1
    track = tracks["items"][0]
    assert track["title"] == "Track One"
    assert track["effective_bpm"] == 126.0
    assert track["effective_key"] == "8A"
    assert track["locations"][0]["external_metadata"]["local_path"] == "/Users/test/Music/track-one.mp3"


def test_agent_sync_links_by_content_hash(tmp_path: Path):
    client = _client(tmp_path)
    register = client.post(
        "/api/v1/auth/register",
        json={"email": "link@test.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {register.json()['access_token']}"}

    first = client.post(
        "/api/v1/agent/sync",
        headers=headers,
        json={
            "device_id": "desktop-test-2",
            "tracks": [
                {
                    "content_hash": "shared-hash",
                    "local_path": "/music/a.mp3",
                    "title": "Shared Track",
                }
            ],
        },
    )
    assert first.json()["inserted"] == 1

    second = client.post(
        "/api/v1/agent/sync",
        headers=headers,
        json={
            "device_id": "desktop-test-3",
            "tracks": [
                {
                    "content_hash": "shared-hash",
                    "local_path": "/other/b.mp3",
                    "title": "Shared Track",
                }
            ],
        },
    )
    assert second.json()["linked"] == 1

    tracks = client.get("/api/v1/tracks", headers=headers).json()
    assert tracks["total"] == 1


def test_itunes_xml_upload_endpoint(tmp_path: Path):
    client = _client(tmp_path)
    register = client.post(
        "/api/v1/auth/register",
        json={"email": "itunes@test.com", "password": "password123"},
    )
    headers = {"Authorization": f"Bearer {register.json()['access_token']}"}
    fixture = Path(__file__).parent / "fixtures" / "itunes_library.xml"

    with fixture.open("rb") as handle:
        response = client.post(
            "/api/v1/sources/upload/itunes-xml",
            headers=headers,
            files={"file": ("Library.xml", handle, "text/xml")},
        )
    assert response.status_code == 201
    assert response.json()["kind"] == "itunes_xml"


def test_sync_desktop_tracks_use_case(tmp_path: Path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'unit.db'}",
        analyzer="basic",
        auto_create_schema=True,
    )
    container = build_container(settings)
    result = SyncDesktopTracks(container.uow_factory).execute(
        device_id="unit-device",
        device_name="Unit Device",
        source_name="music",
        tracks=[
            DesktopSyncTrackPayload(
                content_hash="unit-hash",
                local_path="/music/unit.mp3",
                title="Unit Track",
                analysis=DesktopAnalysisPayload(bpm=120.0, musical_key="5A"),
            )
        ],
    )
    assert result.inserted == 1
    assert result.failed == 0
