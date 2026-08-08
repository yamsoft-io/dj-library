from dj_library.application.models import ExternalTrackAnalysisResult
from dj_library.application.services.track_analysis_tracking import (
    analysis_failure_message,
    apply_analysis_result,
)


def test_apply_analysis_result_records_failure():
    meta = apply_analysis_result(
        {"spotify_id": "abc"},
        ExternalTrackAnalysisResult.failure("rate limit", status_code=429, provider="music_metrics"),
        via="test",
    )
    assert meta["analysis_status"] == "failed"
    assert meta["analysis_error"] == "rate limit"
    assert meta["analysis_status_code"] == 429
    assert meta["analysis_via"] == "test"


def test_analysis_failure_message_formats_track_label():
    message = analysis_failure_message(
        uri="spotify:track:xyz",
        title="Denna",
        artist="Artist",
        meta={"analysis_status": "failed", "analysis_error": "rate limit", "analysis_status_code": 429},
    )
    assert message == "Denna (Artist): rate limit (HTTP 429)"
