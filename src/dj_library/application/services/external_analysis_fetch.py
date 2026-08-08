"""Fetch external track analysis with sensible identifier priority."""

from __future__ import annotations

from dj_library.application.models import ExternalTrackAnalysisResult
from dj_library.application.ports.external_analysis import ExternalTrackAnalysisPort


def fetch_external_analysis(
    client: ExternalTrackAnalysisPort,
    *,
    spotify_id: str | None = None,
    isrc: str | None = None,
    title: str | None = None,
    artist: str | None = None,
) -> ExternalTrackAnalysisResult:
    """Try ISRC, then title/artist, then Spotify ID (RapidAPI-style APIs only)."""
    last: ExternalTrackAnalysisResult | None = None
    if isrc:
        last = client.analyze_by_isrc(str(isrc))
        if last.ok:
            return last
    if title:
        last = client.analyze_by_metadata(title, artist)
        if last.ok:
            return last
    if spotify_id:
        last = client.analyze_spotify_track(str(spotify_id))
        if last.ok:
            return last
    if last is not None:
        return last
    return ExternalTrackAnalysisResult.failure("no ISRC, title, or Spotify ID to analyze")
