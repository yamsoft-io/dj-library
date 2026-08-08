"""Free community metadata: MusicBrainz + AcousticBrainz (no API key, rate-limited)."""

from __future__ import annotations

import logging
import time

import httpx

from dj_library.application.models import ExternalTrackAnalysisResult
from dj_library.application.services.pitch_notation import (
    pitch_name_to_index,
    spotify_pitch_to_camelot,
    spotify_pitch_to_name,
)

logger = logging.getLogger(__name__)

MUSICBRAINZ_API = "https://musicbrainz.org/ws/2"
ACOUSTICBRAINZ_API = "https://acousticbrainz.org/api/v1"
DEFAULT_USER_AGENT = "dj-library-copilot/0.2 (local-first DJ library)"


class AcousticBrainzClient:
    """Lookup BPM/key from AcousticBrainz using MusicBrainz recording IDs."""

    PROVIDER = "acousticbrainz"

    def __init__(
        self,
        user_agent: str = DEFAULT_USER_AGENT,
        min_interval_seconds: float = 1.1,
    ):
        self._user_agent = user_agent
        self._min_interval = min_interval_seconds
        self._last_musicbrainz_call = 0.0

    def _wait_musicbrainz(self) -> None:
        elapsed = time.monotonic() - self._last_musicbrainz_call
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        self._last_musicbrainz_call = time.monotonic()

    def _musicbrainz_get(self, path: str, params: dict[str, str] | None = None) -> dict | None:
        self._wait_musicbrainz()
        try:
            response = httpx.get(
                f"{MUSICBRAINZ_API}{path}",
                params=params,
                headers={"User-Agent": self._user_agent},
                timeout=20.0,
            )
        except httpx.HTTPError as exc:
            logger.warning("MusicBrainz request failed: %s", exc)
            return None
        if response.status_code != 200:
            logger.warning("MusicBrainz %s returned %s", path, response.status_code)
            return None
        try:
            payload = response.json()
        except ValueError:
            return None
        return payload if isinstance(payload, dict) else None

    def _recording_mbid_from_isrc(self, isrc: str) -> str | None:
        payload = self._musicbrainz_get(f"/isrc/{isrc}", {"fmt": "json"})
        if not payload:
            return None
        recordings = payload.get("recordings") or []
        if not recordings:
            return None
        return recordings[0].get("id")

    def _recording_mbid_from_metadata(self, title: str, artist: str | None) -> str | None:
        query = f'recording:"{title}"'
        if artist:
            query += f' AND artist:"{artist}"'
        payload = self._musicbrainz_get("/recording/", {"query": query, "fmt": "json", "limit": "1"})
        if not payload:
            return None
        recordings = payload.get("recordings") or []
        if not recordings:
            return None
        return recordings[0].get("id")

    def _fetch_acousticbrainz(self, mbid: str) -> ExternalTrackAnalysisResult:
        try:
            response = httpx.get(
                f"{ACOUSTICBRAINZ_API}/{mbid}/low-level",
                timeout=25.0,
            )
        except httpx.HTTPError as exc:
            return ExternalTrackAnalysisResult.failure(str(exc), provider=self.PROVIDER)
        if response.status_code == 404:
            return ExternalTrackAnalysisResult.failure(
                "no AcousticBrainz data for this recording",
                status_code=404,
                provider=self.PROVIDER,
            )
        if response.status_code >= 400:
            return ExternalTrackAnalysisResult.failure(
                response.text[:200] or f"HTTP {response.status_code}",
                status_code=response.status_code,
                provider=self.PROVIDER,
            )
        try:
            payload = response.json()
        except ValueError:
            return ExternalTrackAnalysisResult.failure("invalid JSON from AcousticBrainz", provider=self.PROVIDER)
        if not isinstance(payload, dict):
            return ExternalTrackAnalysisResult.failure("unexpected AcousticBrainz response", provider=self.PROVIDER)
        rhythm = payload.get("rhythm") or {}
        tonal = payload.get("tonal") or {}
        bpm = rhythm.get("bpm")
        key_name = tonal.get("key_key")
        key_scale = tonal.get("key_scale")
        if bpm is None and key_name is None:
            return ExternalTrackAnalysisResult.failure(
                "AcousticBrainz entry has no BPM or key",
                provider=self.PROVIDER,
            )
        key_index = pitch_name_to_index(str(key_name)) if key_name else None
        mode = 1 if key_scale == "major" else 0 if key_scale == "minor" else None
        camelot = spotify_pitch_to_camelot(key_index, mode)
        key_label = spotify_pitch_to_name(key_index, mode) if key_index is not None else None
        danceability = rhythm.get("danceability")
        data = {
            "provider": self.PROVIDER,
            "tempo": float(bpm) if bpm is not None else None,
            "camelot": camelot,
            "key": key_name,
            "mode": key_scale,
            "key_name": key_label,
            "danceability": float(danceability) if danceability is not None else None,
            "musicbrainz_recording_id": mbid,
        }
        return ExternalTrackAnalysisResult.success(data, provider=self.PROVIDER)

    def analyze_by_isrc(self, isrc: str) -> ExternalTrackAnalysisResult:
        mbid = self._recording_mbid_from_isrc(isrc)
        if not mbid:
            return ExternalTrackAnalysisResult.failure(
                f"no MusicBrainz recording for ISRC {isrc}",
                provider=self.PROVIDER,
            )
        return self._fetch_acousticbrainz(mbid)

    def analyze_by_metadata(self, title: str, artist: str | None = None) -> ExternalTrackAnalysisResult:
        mbid = self._recording_mbid_from_metadata(title, artist)
        if not mbid:
            return ExternalTrackAnalysisResult.failure(
                f"no MusicBrainz match for {title}",
                provider=self.PROVIDER,
            )
        return self._fetch_acousticbrainz(mbid)

    def analyze_spotify_track(self, spotify_id: str) -> ExternalTrackAnalysisResult:
        return ExternalTrackAnalysisResult.failure(
            "AcousticBrainz requires ISRC or title/artist (not Spotify ID alone)",
            provider=self.PROVIDER,
        )
