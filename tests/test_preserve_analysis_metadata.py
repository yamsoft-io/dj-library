from dj_library.application.services.track_analysis_tracking import (
    has_analysis_metadata,
    preserve_existing_analysis_metadata,
)


def test_preserve_existing_analysis_metadata_keeps_bpm_fields():
    existing = {
        "spotify_id": "abc",
        "analysis_status": "ok",
        "camelot": "8B",
        "spotify_tempo": 128.0,
        "analysis_provider": "music_metrics",
    }
    new = {"spotify_id": "abc", "analysis_status": "failed", "analysis_error": "rate limit"}
    merged = preserve_existing_analysis_metadata(new, existing)
    assert merged["analysis_status"] == "ok"
    assert merged["camelot"] == "8B"
    assert "analysis_error" not in merged


def test_has_analysis_metadata():
    assert has_analysis_metadata({"camelot": "5A"})
    assert not has_analysis_metadata({"spotify_id": "x"})
