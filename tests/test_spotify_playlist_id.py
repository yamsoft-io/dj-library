import pytest

from dj_library.adapters.outbound.sources.spotify_playlist import extract_playlist_id


@pytest.mark.parametrize(
    "location,expected",
    [
        ("6sGsmfFXRsRFRF9PiTgidl", "6sGsmfFXRsRFRF9PiTgidl"),
        (
            "https://open.spotify.com/playlist/6sGsmfFXRsRFRF9PiTgidl",
            "6sGsmfFXRsRFRF9PiTgidl",
        ),
        (
            "spotify:playlist:6sGsmfFXRsRFRF9PiTgidl",
            "6sGsmfFXRsRFRF9PiTgidl",
        ),
    ],
)
def test_extract_playlist_id(location: str, expected: str) -> None:
    assert extract_playlist_id(location) == expected


def test_extract_playlist_id_rejects_invalid() -> None:
    with pytest.raises(ValueError, match="Could not parse"):
        extract_playlist_id("not-a-playlist")
