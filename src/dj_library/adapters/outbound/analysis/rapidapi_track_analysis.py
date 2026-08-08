"""RapidAPI track analysis clients."""

from __future__ import annotations

import logging
import time

import httpx

from dj_library.application.models import ExternalTrackAnalysisResult
from dj_library.application.services.external_analysis_normalizer import (
    normalize_external_analysis_payload,
)

logger = logging.getLogger(__name__)


def _parse_error_body(response: httpx.Response) -> str:
    try:
        payload = response.json()
        if isinstance(payload, dict):
            for key in ("message", "error", "detail"):
                value = payload.get(key)
                if value:
                    return str(value)
            if payload.get("result") == "error" and payload.get("message"):
                return str(payload["message"])
    except Exception:
        pass
    text = response.text.strip()
    return text[:200] if text else f"HTTP {response.status_code}"


class MusicMetricsTrackAnalysisClient:
    """Music Metrics — Spotify Audio Features / Track Analysis on RapidAPI."""

    DEFAULT_HOST = "spotify-audio-features-track-analysis.p.rapidapi.com"
    PATH = "/tracks/spotify_audio_features"
    PROVIDER = "music_metrics"

    def __init__(self, rapidapi_key: str, rapidapi_host: str | None = None):
        if not rapidapi_key:
            raise ValueError("RapidAPI key is required")
        self._rapidapi_key = rapidapi_key
        self._rapidapi_host = rapidapi_host or self.DEFAULT_HOST
        self._base_url = f"https://{self._rapidapi_host}"

    def _headers(self) -> dict[str, str]:
        return {
            "x-rapidapi-key": self._rapidapi_key,
            "x-rapidapi-host": self._rapidapi_host,
        }

    def _request(self, params: dict[str, str]) -> ExternalTrackAnalysisResult:
        try:
            response = httpx.get(
                f"{self._base_url}{self.PATH}",
                params=params,
                headers=self._headers(),
                timeout=30.0,
            )
        except httpx.HTTPError as exc:
            logger.warning("Music Metrics request failed: %s", exc)
            return ExternalTrackAnalysisResult.failure(
                str(exc),
                provider=self.PROVIDER,
            )
        if response.status_code >= 400 or response.status_code == 300:
            error = _parse_error_body(response)
            logger.warning(
                "Music Metrics analysis failed (%s): %s params=%s",
                response.status_code,
                error,
                params,
            )
            return ExternalTrackAnalysisResult.failure(
                error,
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        try:
            payload = response.json()
        except ValueError:
            return ExternalTrackAnalysisResult.failure(
                "invalid JSON response",
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        if not isinstance(payload, dict):
            return ExternalTrackAnalysisResult.failure(
                "unexpected response shape",
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        if payload.get("result") == "error":
            return ExternalTrackAnalysisResult.failure(
                str(payload.get("message") or "analysis error"),
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        normalized = normalize_external_analysis_payload(payload)
        if not normalized:
            return ExternalTrackAnalysisResult.failure(
                "no analysis fields in response",
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        return ExternalTrackAnalysisResult.success(normalized, provider=self.PROVIDER)

    def analyze_spotify_track(self, spotify_id: str) -> ExternalTrackAnalysisResult:
        return self._request({"spotify_track_id": spotify_id})

    def analyze_by_metadata(self, title: str, artist: str | None = None) -> ExternalTrackAnalysisResult:
        return ExternalTrackAnalysisResult.failure(
            "title/artist lookup not supported by Music Metrics API",
            provider=self.PROVIDER,
        )

    def analyze_by_isrc(self, isrc: str) -> ExternalTrackAnalysisResult:
        return self._request({"isrc": isrc})


class SoundNetClient:
    """SoundNet Track Analysis API (different RapidAPI product)."""

    BASE_URL = "https://track-analysis.p.rapidapi.com"
    RAPIDAPI_HOST = "track-analysis.p.rapidapi.com"
    PROVIDER = "soundnet"

    def __init__(self, rapidapi_key: str):
        if not rapidapi_key:
            raise ValueError("SoundNet RapidAPI key is required")
        self._rapidapi_key = rapidapi_key

    def _headers(self) -> dict[str, str]:
        return {
            "x-rapidapi-key": self._rapidapi_key,
            "x-rapidapi-host": self.RAPIDAPI_HOST,
        }

    def _request(self, url: str, params: dict[str, str] | None = None) -> ExternalTrackAnalysisResult:
        try:
            response = httpx.get(url, params=params, headers=self._headers(), timeout=30.0)
        except httpx.HTTPError as exc:
            logger.warning("SoundNet request failed: %s", exc)
            return ExternalTrackAnalysisResult.failure(str(exc), provider=self.PROVIDER)
        if response.status_code >= 400:
            error = _parse_error_body(response)
            logger.warning("SoundNet analysis failed (%s): %s", response.status_code, error)
            return ExternalTrackAnalysisResult.failure(
                error,
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        try:
            payload = response.json()
        except ValueError:
            return ExternalTrackAnalysisResult.failure(
                "invalid JSON response",
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        if not isinstance(payload, dict):
            return ExternalTrackAnalysisResult.failure(
                "unexpected response shape",
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        normalized = normalize_external_analysis_payload(payload)
        if not normalized:
            return ExternalTrackAnalysisResult.failure(
                "no analysis fields in response",
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        return ExternalTrackAnalysisResult.success(normalized, provider=self.PROVIDER)

    def analyze_spotify_track(self, spotify_id: str) -> ExternalTrackAnalysisResult:
        return self._request(f"{self.BASE_URL}/pktx/spotify/{spotify_id}")

    def analyze_by_metadata(self, title: str, artist: str | None = None) -> ExternalTrackAnalysisResult:
        params: dict[str, str] = {"song": title}
        if artist:
            params["artist"] = artist
        return self._request(f"{self.BASE_URL}/pktx/analysis", params=params)


class ThrottledTrackAnalysisClient:
    """Wraps a port implementation with a minimum delay between requests."""

    def __init__(self, inner, min_interval_seconds: float = 1.0):
        self._inner = inner
        self._min_interval = min_interval_seconds
        self._last_call = 0.0

    def _wait(self):
        elapsed = time.monotonic() - self._last_call
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_call = time.monotonic()

    def analyze_spotify_track(self, spotify_id: str) -> ExternalTrackAnalysisResult:
        self._wait()
        return self._inner.analyze_spotify_track(spotify_id)

    def analyze_by_metadata(self, title: str, artist: str | None = None) -> ExternalTrackAnalysisResult:
        self._wait()
        return self._inner.analyze_by_metadata(title, artist)

    def analyze_by_isrc(self, isrc: str) -> ExternalTrackAnalysisResult:
        self._wait()
        fn = getattr(self._inner, "analyze_by_isrc", None)
        if fn is None:
            return ExternalTrackAnalysisResult.failure("ISRC lookup not supported")
        return fn(isrc)
