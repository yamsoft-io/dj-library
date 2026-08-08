"""Record external track analysis attempts on import candidates and locations."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from dj_library.application.models import ExternalTrackAnalysisResult


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


_ANALYSIS_META_KEYS = (
    "analysis_status",
    "analysis_provider",
    "analysis_via",
    "analysis_attempted_at",
    "camelot",
    "key_name",
    "spotify_tempo",
    "soundnet_tempo",
    "spotify_energy",
    "energy",
    "danceability",
    "valence",
    "happiness",
    "track_analysis",
    "soundnet",
    "music_metrics",
    "acousticbrainz",
)


def has_analysis_metadata(meta: dict) -> bool:
    if meta.get("analysis_status") == "ok":
        return True
    return bool(meta.get("camelot") or meta.get("spotify_tempo") or meta.get("soundnet_tempo"))


LOCAL_ANALYSIS_PIPELINES = frozenset(
    {
        "librosa",
        "desktop-librosa",
        "desktop-basic",
        "basic",
        "preview:librosa",
        "preview:basic",
    }
)


def has_local_track_analysis(track) -> bool:
    if track.effective_bpm is not None or track.effective_key:
        return True
    return any(
        item.pipeline in LOCAL_ANALYSIS_PIPELINES
        and (item.bpm is not None or item.musical_key)
        for item in track.analyses
    )


def preserve_existing_analysis_metadata(
    new_meta: dict,
    existing_meta: dict,
) -> dict:
    """Keep successful analysis fields from an existing location on re-import."""
    if not existing_meta or not has_analysis_metadata(existing_meta):
        return new_meta
    merged = dict(new_meta)
    for key in _ANALYSIS_META_KEYS:
        if existing_meta.get(key) is not None:
            merged[key] = existing_meta[key]
    merged.pop("analysis_error", None)
    merged.pop("analysis_status_code", None)
    return merged


def apply_analysis_result(
    meta: dict[str, Any],
    result: ExternalTrackAnalysisResult,
    *,
    via: str,
    preserve_ok: bool = True,
) -> dict[str, Any]:
    if preserve_ok and not result.ok and has_analysis_metadata(meta):
        return dict(meta)
    merged = dict(meta)
    merged["analysis_attempted_at"] = _utc_now_iso()
    merged["analysis_via"] = via
    if result.provider:
        merged["analysis_provider"] = result.provider
    if result.ok:
        merged["analysis_status"] = "ok"
        merged.pop("analysis_error", None)
        merged.pop("analysis_status_code", None)
        return merged
    merged["analysis_status"] = "failed"
    merged["analysis_error"] = result.error or "no analysis data returned"
    if result.status_code is not None:
        merged["analysis_status_code"] = result.status_code
    return merged


def analysis_failure_message(
    *,
    uri: str,
    title: str | None,
    artist: str | None,
    meta: dict[str, Any],
) -> str | None:
    if meta.get("analysis_status") != "failed":
        return None
    label = title or uri
    if artist:
        label = f"{label} ({artist})"
    error = meta.get("analysis_error") or "analysis failed"
    code = meta.get("analysis_status_code")
    if code is not None:
        return f"{label}: {error} (HTTP {code})"
    return f"{label}: {error}"
