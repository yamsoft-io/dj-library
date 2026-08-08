"""Normalize SoundNet API payloads for import and persistence."""

from typing import Any


def merge_soundnet_metadata(meta: dict[str, Any], soundnet: dict[str, Any]) -> dict[str, Any]:
    merged = dict(meta)
    merged["track_analysis"] = True
    merged["soundnet"] = soundnet.get("provider") == "soundnet"
    merged["music_metrics"] = soundnet.get("provider") == "music_metrics"
    merged["acousticbrainz"] = soundnet.get("provider") == "acousticbrainz"
    if soundnet.get("provider"):
        merged["analysis_provider"] = soundnet["provider"]
    if soundnet.get("camelot"):
        merged["camelot"] = soundnet["camelot"]
    if soundnet.get("key_name"):
        merged["key_name"] = soundnet["key_name"]
    elif soundnet.get("key"):
        mode = soundnet.get("mode")
        merged["key_name"] = f"{soundnet['key']} {mode}".strip() if mode else str(soundnet["key"])
    if soundnet.get("tempo") is not None:
        merged["soundnet_tempo"] = soundnet["tempo"]
        merged["spotify_tempo"] = soundnet["tempo"]
    if soundnet.get("energy") is not None:
        merged["spotify_energy"] = soundnet["energy"]
    if soundnet.get("happiness") is not None:
        merged["valence"] = soundnet["happiness"]
    if soundnet.get("popularity") is not None:
        merged["popularity"] = soundnet.get("popularity")
    for field in (
        "energy",
        "danceability",
        "happiness",
        "acousticness",
        "instrumentalness",
        "liveness",
        "speechiness",
    ):
        if soundnet.get(field) is not None:
            merged[field] = soundnet[field]
    if soundnet.get("loudness") is not None:
        merged["loudness"] = soundnet["loudness"]
    return merged


def analysis_from_soundnet(soundnet: dict[str, Any]) -> tuple[float | None, str | None, float | None]:
    tempo = soundnet.get("tempo")
    bpm = float(tempo) if tempo is not None else None
    key = soundnet.get("camelot")
    if not key and soundnet.get("key"):
        mode = soundnet.get("mode")
        key_name = f"{soundnet['key']} {mode}".strip() if mode else str(soundnet["key"])
        key = key_name
    energy = soundnet.get("energy")
    if energy is not None:
        energy = float(energy)
        if energy > 1.0:
            energy = energy / 100.0
    return bpm, key, energy
