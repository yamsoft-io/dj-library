from dj_library.application.services.soundnet_metadata import (
    analysis_from_soundnet,
    merge_soundnet_metadata,
)


def test_merge_soundnet_metadata_sets_flags_and_fields():
    merged = merge_soundnet_metadata(
        {"spotify_id": "abc"},
        {
            "provider": "soundnet",
            "camelot": "8B",
            "key": "C",
            "mode": "major",
            "tempo": 128,
            "energy": 72,
            "danceability": 0.8,
        },
    )
    assert merged["track_analysis"] is True
    assert merged["soundnet"] is True
    assert merged["camelot"] == "8B"
    assert merged["key_name"] == "C major"
    assert merged["soundnet_tempo"] == 128
    assert merged["energy"] == 72


def test_analysis_from_soundnet_normalizes_energy_and_key():
    bpm, key, energy = analysis_from_soundnet(
        {
            "tempo": 120,
            "camelot": "5A",
            "energy": 85,
        }
    )
    assert bpm == 120.0
    assert key == "5A"
    assert energy == 0.85


def test_analysis_from_soundnet_falls_back_to_key_name():
    bpm, key, energy = analysis_from_soundnet(
        {
            "tempo": 100,
            "key": "G",
            "mode": "minor",
            "energy": 0.4,
        }
    )
    assert bpm == 100.0
    assert key == "G minor"
    assert energy == 0.4
