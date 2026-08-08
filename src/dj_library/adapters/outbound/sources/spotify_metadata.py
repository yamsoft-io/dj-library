"""Spotify key/BPM helpers and metadata enrichment."""

from typing import Any

from dj_library.application.services.pitch_notation import (
    spotify_pitch_to_camelot,
    spotify_pitch_to_name,
)
def merge_track_metadata(
    *,
    playlist_track: dict[str, Any],
    api_track: dict[str, Any] | None,
    audio_features: dict[str, Any] | None,
) -> dict[str, Any]:
    api_track = api_track or {}
    album = api_track.get("album") or playlist_track.get("album") or {}
    external_urls = api_track.get("external_urls") or playlist_track.get("external_urls") or {}
    spotify_id = api_track.get("id") or playlist_track.get("id")

    preview_url = api_track.get("preview_url") or playlist_track.get("preview_url")
    meta: dict[str, Any] = {
        "spotify_id": spotify_id,
        "preview_url": preview_url,
        "spotify_uri": api_track.get("uri") or playlist_track.get("uri"),
        "spotify_url": external_urls.get("spotify"),
        "album_art_url": (album.get("images") or [{}])[0].get("url"),
        "explicit": api_track.get("explicit") or playlist_track.get("explicit"),
        "popularity": api_track.get("popularity"),
        "release_date": album.get("release_date"),
    }

    external_ids = api_track.get("external_ids") or playlist_track.get("external_ids") or {}
    if external_ids.get("isrc"):
        meta["isrc"] = external_ids.get("isrc")

    if audio_features:
        meta["danceability"] = audio_features.get("danceability")
        meta["valence"] = audio_features.get("valence")
        meta["acousticness"] = audio_features.get("acousticness")
        meta["instrumentalness"] = audio_features.get("instrumentalness")
        meta["liveness"] = audio_features.get("liveness")
        meta["speechiness"] = audio_features.get("speechiness")
        meta["spotify_energy"] = audio_features.get("energy")
        meta["spotify_tempo"] = audio_features.get("tempo")
        meta["spotify_key"] = audio_features.get("key")
        meta["spotify_mode"] = audio_features.get("mode")
        meta["camelot"] = spotify_pitch_to_camelot(
            audio_features.get("key"), audio_features.get("mode")
        )
        meta["key_name"] = spotify_pitch_to_name(
            audio_features.get("key"), audio_features.get("mode")
        )

    return meta


def analysis_from_audio_features(features: dict[str, Any]) -> tuple[float | None, str | None, float | None]:
    bpm = features.get("tempo")
    key = spotify_pitch_to_camelot(features.get("key"), features.get("mode"))
    energy = features.get("energy")
    return (
        float(bpm) if bpm is not None else None,
        key,
        float(energy) if energy is not None else None,
    )
