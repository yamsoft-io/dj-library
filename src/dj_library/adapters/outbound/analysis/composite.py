"""Chain multiple track analysis providers (free sources first)."""

from __future__ import annotations

import logging

from dj_library.application.models import ExternalTrackAnalysisResult

logger = logging.getLogger(__name__)


class CompositeTrackAnalysisClient:
    def __init__(self, clients: list):
        self._clients = clients

    def _first_success(
        self,
        method: str,
        *args,
        **kwargs,
    ) -> ExternalTrackAnalysisResult:
        last: ExternalTrackAnalysisResult | None = None
        for client in self._clients:
            fn = getattr(client, method, None)
            if fn is None:
                continue
            result = fn(*args, **kwargs)
            if result.ok:
                return result
            last = result
            logger.info(
                "Track analysis via %s failed: %s",
                getattr(client, "PROVIDER", type(client).__name__),
                result.error,
            )
        if last is not None:
            return last
        return ExternalTrackAnalysisResult.failure("no analysis providers configured")

    def analyze_spotify_track(self, spotify_id: str) -> ExternalTrackAnalysisResult:
        return self._first_success("analyze_spotify_track", spotify_id)

    def analyze_by_metadata(self, title: str, artist: str | None = None) -> ExternalTrackAnalysisResult:
        return self._first_success("analyze_by_metadata", title, artist)

    def analyze_by_isrc(self, isrc: str) -> ExternalTrackAnalysisResult:
        return self._first_success("analyze_by_isrc", isrc)
