"""Normalize third-party track analysis API payloads (Music Metrics, SoundNet, etc.)."""

from typing import Any

from dj_library.application.services.pitch_notation import pitch_name_to_index, spotify_pitch_to_camelot, spotify_pitch_to_name


def _parse_mode(mode: Any) -> int | None:
    if mode is None:
        return None
    if isinstance(mode, str):
        lowered = mode.strip().lower()
        if lowered == "major":
            return 1
        if lowered == "minor":
            return 0
    try:
        value = int(float(str(mode)))
        return value if value in (0, 1) else None
    except (TypeError, ValueError):
        return None


def _parse_key_index(key: Any) -> int | None:
    if isinstance(key, int) and 0 <= key <= 11:
        return key
    if isinstance(key, str):
        return pitch_name_to_index(key)
    return None


def _to_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def normalize_external_analysis_payload(payload: dict[str, Any]) -> dict[str, Any] | None:
    """Return a canonical analysis dict (tempo, camelot, energy, danceability, …)."""
    if not payload:
        return None

    if payload.get("result") == "success" and isinstance(payload.get("audio_features"), dict):
        features = payload["audio_features"]
        key_index = pitch_name_to_index(features.get("key")) if isinstance(features.get("key"), str) else _parse_key_index(features.get("key"))
        mode = _parse_mode(features.get("mode"))
        tempo = _to_float(features.get("tempo"))
        energy = _to_float(features.get("energy"))
        camelot = spotify_pitch_to_camelot(key_index, mode)
        key_name = spotify_pitch_to_name(key_index, mode)
        return {
            "provider": "music_metrics",
            "tempo": tempo,
            "energy": energy,
            "camelot": camelot,
            "key": features.get("key"),
            "mode": "major" if mode == 1 else "minor" if mode == 0 else None,
            "key_name": key_name,
            "danceability": _to_float(features.get("danceability")),
            "happiness": _to_float(features.get("valence")),
            "acousticness": _to_float(features.get("acousticness")),
            "instrumentalness": _to_float(features.get("instrumentalness")),
            "liveness": _to_float(features.get("liveness")),
            "speechiness": _to_float(features.get("speechiness")),
            "loudness": features.get("loudness"),
            "isrc": payload.get("isrc"),
        }

    if payload.get("tempo") is not None or payload.get("camelot") or payload.get("key"):
        normalized = dict(payload)
        normalized.setdefault("provider", "soundnet")
        if normalized.get("happiness") is None and normalized.get("valence") is not None:
            normalized["happiness"] = _to_float(normalized.get("valence"))
        return normalized

    return None
