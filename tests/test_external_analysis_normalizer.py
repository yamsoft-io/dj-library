from dj_library.application.services.external_analysis_normalizer import normalize_external_analysis_payload


def test_normalize_music_metrics_payload():
    normalized = normalize_external_analysis_payload(
        {
            "result": "success",
            "spotify_track_id": "1CUoQSxNsKl99B01em9J6l",
            "isrc": "QMDA72542993",
            "audio_features": {
                "danceability": "0.381",
                "energy": "0.259",
                "key": "G",
                "mode": "1.0",
                "valence": "0.123",
                "tempo": "103.242",
            },
        }
    )
    assert normalized is not None
    assert normalized["provider"] == "music_metrics"
    assert normalized["tempo"] == 103.242
    assert normalized["energy"] == 0.259
    assert normalized["camelot"] == "9B"
    assert normalized["key_name"] == "G major"
