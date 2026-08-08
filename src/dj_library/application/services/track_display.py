from __future__ import annotations

from typing import Any

from dj_library.domain.entities import Track


def track_camelot(track: Track) -> str | None:
    if track.user_metadata and track.user_metadata.key_override:
        return track.user_metadata.key_override
    for location in track.locations:
        meta = location.external_metadata or {}
        camelot = meta.get("camelot")
        if isinstance(camelot, str) and camelot:
            return camelot
    latest = track.latest_analysis
    if latest and latest.musical_key:
        return latest.musical_key
    return None


def track_energy(track: Track) -> float | None:
    for location in track.locations:
        meta = location.external_metadata or {}
        energy = meta.get("spotify_energy")
        if energy is not None:
            return float(energy)
        energy = meta.get("energy")
        if energy is not None:
            value = float(energy)
            return value / 100.0 if value > 1.0 else value
    latest = track.latest_analysis
    if latest and latest.energy is not None:
        return latest.energy
    return None
