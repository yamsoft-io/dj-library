"""Apply external track analysis results to import candidates."""

from __future__ import annotations

from typing import Any

from dj_library.application.models import ExternalTrackAnalysisResult, TrackCandidate
from dj_library.application.services.soundnet_metadata import (
    analysis_from_soundnet,
    merge_soundnet_metadata,
)
from dj_library.application.services.track_analysis_tracking import apply_analysis_result


def apply_external_analysis_to_candidate(
    external_metadata: dict[str, Any],
    candidate: TrackCandidate,
    result: ExternalTrackAnalysisResult,
    *,
    via: str,
) -> dict[str, Any]:
    merged = apply_analysis_result(external_metadata, result, via=via)
    if not result.ok or not result.data:
        return merged
    merged = merge_soundnet_metadata(merged, result.data)
    bpm, musical_key, energy = analysis_from_soundnet(result.data)
    if bpm is not None:
        candidate.bpm = bpm
    if musical_key:
        candidate.musical_key = musical_key
    if energy is not None:
        merged["spotify_energy"] = energy
    return merged
