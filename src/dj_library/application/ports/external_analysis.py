from typing import Protocol

from dj_library.application.models import ExternalTrackAnalysisResult


class ExternalTrackAnalysisPort(Protocol):
    """Third-party musical fingerprint APIs (e.g. RapidAPI track analysis)."""

    def analyze_spotify_track(self, spotify_id: str) -> ExternalTrackAnalysisResult: ...

    def analyze_by_metadata(
        self, title: str, artist: str | None = None
    ) -> ExternalTrackAnalysisResult: ...

    def analyze_by_isrc(self, isrc: str) -> ExternalTrackAnalysisResult: ...
