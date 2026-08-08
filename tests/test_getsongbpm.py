from unittest.mock import patch

import httpx

from dj_library.adapters.outbound.analysis.getsongbpm import (
    GetSongBPMClient,
    normalize_getsongbpm_payload,
)


def test_normalize_getsongbpm_payload_parses_tempo_and_camelot() -> None:
    normalized = normalize_getsongbpm_payload(
        {
            "tempo": "128",
            "camelot": "8A",
            "key_of": "A minor",
            "song_id": "abc123",
        }
    )
    assert normalized is not None
    assert normalized["provider"] == "getsongbpm"
    assert normalized["tempo"] == 128.0
    assert normalized["camelot"] == "8A"
    assert normalized["key_name"] == "A minor"


def test_normalize_getsongbpm_payload_parses_key_name_without_camelot() -> None:
    normalized = normalize_getsongbpm_payload(
        {
            "tempo": "120",
            "key_of": "G major",
        }
    )
    assert normalized is not None
    assert normalized["camelot"] == "9B"
    assert normalized["key_name"] == "G major"


def test_analyze_by_metadata_uses_search_match() -> None:
    client = GetSongBPMClient("test-key")

    def fake_get(path: str, params: dict[str, str]) -> httpx.Response:
        if path == "/search/":
            return httpx.Response(
                200,
                json={
                    "search": [
                        {
                            "song_id": "song1",
                            "song_title": "Strobe",
                            "tempo": "128",
                            "camelot": "8A",
                            "key_of": "A minor",
                            "artist": [{"name": "deadmau5"}],
                        }
                    ]
                },
                request=httpx.Request("GET", "https://api.getsongbpm.com/search/"),
            )
        raise AssertionError(f"unexpected path {path}")

    with patch.object(client, "_get", side_effect=fake_get):
        result = client.analyze_by_metadata("Strobe", "deadmau5")

    assert result.ok
    assert result.data is not None
    assert result.data["tempo"] == 128.0
    assert result.data["camelot"] == "8A"
    assert result.provider == "getsongbpm"


def test_analyze_by_metadata_fetches_song_when_search_lacks_tempo() -> None:
    client = GetSongBPMClient("test-key")

    def fake_get(path: str, params: dict[str, str]) -> httpx.Response:
        if path == "/search/":
            return httpx.Response(
                200,
                json={
                    "search": [
                        {
                            "id": "song1",
                            "title": "One More Time",
                            "name": "Daft Punk",
                        }
                    ]
                },
                request=httpx.Request("GET", "https://api.getsongbpm.com/search/"),
            )
        if path == "/song/":
            return httpx.Response(
                200,
                json={"song": {"id": "song1", "tempo": "123", "key": "2A"}},
                request=httpx.Request("GET", "https://api.getsongbpm.com/song/"),
            )
        raise AssertionError(f"unexpected path {path}")

    with patch.object(client, "_get", side_effect=fake_get):
        result = client.analyze_by_metadata("One More Time", "Daft Punk")

    assert result.ok
    assert result.data is not None
    assert result.data["tempo"] == 123.0
    assert result.data["camelot"] == "2A"


def test_analyze_spotify_track_is_not_supported() -> None:
    client = GetSongBPMClient("test-key")
    result = client.analyze_spotify_track("spotify-track-id")
    assert not result.ok
    assert "Spotify ID" in (result.error or "")
