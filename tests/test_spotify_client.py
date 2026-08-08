from unittest.mock import MagicMock, patch

import httpx

from dj_library.adapters.outbound.sources.spotify_playlist import SpotifyClient


def _response(status_code: int, *, json_data: dict | None = None, headers: dict | None = None) -> httpx.Response:
    return httpx.Response(
        status_code,
        request=httpx.Request("GET", "https://api.spotify.com/v1/test"),
        json=json_data or {},
        headers=headers or {},
    )


def test_get_tracks_skips_per_track_fallback_on_403() -> None:
    client = SpotifyClient("id", "secret")
    client.REQUEST_DELAY_SECONDS = 0

    with patch.object(client, "_get") as mock_get:
        mock_get.side_effect = [
            _response(403),
        ]
        tracks = client.get_tracks("token", ["abc123", "def456"])

    assert tracks == {}
    assert mock_get.call_count == 1
    assert client._batch_tracks_supported is False


def test_get_tracks_retries_429_then_succeeds() -> None:
    client = SpotifyClient("id", "secret")
    client.REQUEST_DELAY_SECONDS = 0

    with patch("dj_library.adapters.outbound.sources.spotify_playlist.time.sleep"):
        with patch("dj_library.adapters.outbound.sources.spotify_playlist.httpx.request") as mock_request:
            mock_request.side_effect = [
                _response(429, headers={"Retry-After": "0"}),
                _response(200, json_data={"tracks": [{"id": "abc123", "name": "Probe"}]}),
                _response(200, json_data={"tracks": [{"id": "abc123", "name": "Track"}]}),
            ]
            tracks = client.get_tracks("token", ["abc123"])

    assert tracks["abc123"]["name"] == "Track"
    assert mock_request.call_count == 3
