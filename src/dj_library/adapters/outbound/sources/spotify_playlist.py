import re
import time
from urllib.parse import urlencode

import httpx

from dj_library.application.models import TrackCandidate
from dj_library.application.ports.external_analysis import ExternalTrackAnalysisPort
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind

from .spotify_metadata import (
    analysis_from_audio_features,
    merge_track_metadata,
)
from dj_library.application.services.external_analysis_fetch import fetch_external_analysis
from dj_library.application.services.track_analysis_tracking import has_analysis_metadata
from dj_library.application.services.soundnet_metadata import (
    analysis_from_soundnet,
    merge_soundnet_metadata,
)


class SpotifyClient:
    TOKEN_URL = "https://accounts.spotify.com/api/token"
    API_BASE = "https://api.spotify.com/v1"
    MAX_RETRIES = 6
    REQUEST_DELAY_SECONDS = 0.05

    def __init__(self, client_id: str, client_secret: str):
        self._client_id = client_id
        self._client_secret = client_secret
        self._batch_tracks_supported: bool | None = None

    def _request(
        self,
        method: str,
        url: str,
        *,
        headers: dict | None = None,
        params: dict | None = None,
        data: dict | None = None,
        auth: tuple[str, str] | None = None,
        timeout: float = 30.0,
    ) -> httpx.Response:
        last_response: httpx.Response | None = None
        for attempt in range(self.MAX_RETRIES):
            response = httpx.request(
                method,
                url,
                headers=headers,
                params=params,
                data=data,
                auth=auth,
                timeout=timeout,
            )
            last_response = response
            if response.status_code != 429:
                return response
            retry_after = response.headers.get("Retry-After")
            if retry_after and retry_after.isdigit():
                delay = float(retry_after)
            else:
                delay = min(2**attempt, 30.0)
            time.sleep(delay)
        assert last_response is not None
        return last_response

    def _get(
        self,
        url: str,
        *,
        headers: dict,
        params: dict | None = None,
        timeout: float = 30.0,
    ) -> httpx.Response:
        response = self._request("GET", url, headers=headers, params=params, timeout=timeout)
        if self.REQUEST_DELAY_SECONDS:
            time.sleep(self.REQUEST_DELAY_SECONDS)
        return response

    def build_authorize_url(self, redirect_uri: str, state: str) -> str:
        params = urlencode(
            {
                "client_id": self._client_id,
                "response_type": "code",
                "redirect_uri": redirect_uri,
                "scope": "playlist-read-private playlist-read-collaborative user-library-read",
                "state": state,
            }
        )
        return f"https://accounts.spotify.com/authorize?{params}"

    def exchange_code(self, code: str, redirect_uri: str) -> dict:
        response = self._request(
            "POST",
            self.TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
            },
            auth=(self._client_id, self._client_secret),
            timeout=30.0,
        )
        if response.is_error:
            detail = response.text
            raise ValueError(f"Spotify token exchange failed ({response.status_code}): {detail}")
        return response.json()

    def refresh_access_token(self, refresh_token: str) -> dict:
        response = self._request(
            "POST",
            self.TOKEN_URL,
            data={"grant_type": "refresh_token", "refresh_token": refresh_token},
            auth=(self._client_id, self._client_secret),
            timeout=30.0,
        )
        response.raise_for_status()
        return response.json()

    def get_me(self, access_token: str) -> dict:
        response = self._get(
            f"{self.API_BASE}/me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return response.json()

    def get_playlist(self, access_token: str, playlist_id: str) -> dict:
        response = self._get(
            f"{self.API_BASE}/playlists/{playlist_id}",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return response.json()

    def list_my_playlists(self, access_token: str, limit: int = 1000) -> list[dict]:
        playlists: list[dict] = []
        url = f"{self.API_BASE}/me/playlists?limit=50"
        headers = {"Authorization": f"Bearer {access_token}"}
        while url and len(playlists) < limit:
            response = self._get(url, headers=headers)
            response.raise_for_status()
            payload = response.json()
            playlists.extend(payload.get("items", []))
            if len(playlists) >= limit:
                break
            url = payload.get("next")
        return playlists[:limit]

    def get_saved_tracks(self, access_token: str, market: str = "US") -> list[dict]:
        items: list[dict] = []
        url = f"{self.API_BASE}/me/tracks?limit=50&market={market}"
        headers = {"Authorization": f"Bearer {access_token}"}
        while url:
            response = self._get(url, headers=headers)
            if response.status_code in {401, 403}:
                raise PermissionError(
                    "Spotify denied access to your Liked Songs. Disconnect and reconnect "
                    "Spotify to grant library read permission."
                )
            response.raise_for_status()
            payload = response.json()
            items.extend(payload.get("items", []))
            url = payload.get("next")
        return items

    def get_tracks(self, access_token: str, track_ids: list[str], market: str = "US") -> dict[str, dict]:
        unique_ids = list(dict.fromkeys(track_ids))
        if not unique_ids:
            return {}
        headers = {"Authorization": f"Bearer {access_token}"}
        tracks: dict[str, dict] = {}
        if self._batch_tracks_supported is False:
            return tracks

        if self._batch_tracks_supported is None:
            probe = self._get(
                f"{self.API_BASE}/tracks",
                headers=headers,
                params={"ids": unique_ids[0], "market": market},
            )
            # New Spotify dev apps return 403 on multi-get /tracks. Playlist and saved-track
            # payloads already include full track objects, so skip redundant per-track fetches.
            if probe.status_code == 403:
                self._batch_tracks_supported = False
                return tracks
            self._batch_tracks_supported = True

        for offset in range(0, len(unique_ids), 50):
            chunk = unique_ids[offset : offset + 50]
            response = self._get(
                f"{self.API_BASE}/tracks",
                headers=headers,
                params={"ids": ",".join(chunk), "market": market},
            )
            if response.status_code in {403, 404}:
                continue
            response.raise_for_status()
            for track in response.json().get("tracks", []):
                if track and track.get("id"):
                    tracks[track["id"]] = track
        return tracks

    def try_get_audio_features(self, access_token: str, track_ids: list[str]) -> dict[str, dict]:
        features: dict[str, dict] = {}
        if not track_ids:
            return features
        headers = {"Authorization": f"Bearer {access_token}"}
        for offset in range(0, len(track_ids), 50):
            chunk = track_ids[offset : offset + 50]
            response = self._get(
                f"{self.API_BASE}/audio-features",
                headers=headers,
                params={"ids": ",".join(chunk)},
            )
            if response.status_code in {403, 429}:
                return features
            if response.is_error:
                return features
            for item in response.json().get("audio_features", []):
                if item and item.get("id"):
                    features[item["id"]] = item
        return features

    def get_playlist_tracks(self, access_token: str, playlist_id: str) -> list[dict]:
        me = self.get_me(access_token)
        my_id = me.get("id")
        playlist = self.get_playlist(access_token, playlist_id)
        owner_id = (playlist.get("owner") or {}).get("id")
        owner_name = (playlist.get("owner") or {}).get("display_name") or owner_id
        playlist_name = playlist.get("name") or playlist_id
        collaborative = bool(playlist.get("collaborative"))

        if my_id and owner_id and owner_id != my_id and not collaborative:
            raise PermissionError(
                f"Spotify playlist \"{playlist_name}\" is owned by {owner_name} ({owner_id}), "
                f"not your account ({my_id}). Third-party apps can only import track lists from "
                "playlists you created or collaborate on. In Spotify: open the playlist → "
                "⋯ → Add to Your Library, then Duplicate playlist (or create a new playlist "
                "and add the tracks) and import that copy."
            )

        items: list[dict] = []
        url = f"{self.API_BASE}/playlists/{playlist_id}/items?limit=100"
        headers = {"Authorization": f"Bearer {access_token}"}
        while url:
            response = self._get(url, headers=headers)
            if response.status_code in {401, 403}:
                raise PermissionError(
                    f"Spotify denied track access for \"{playlist_name}\" ({response.status_code}). "
                    "Spotify-generated playlists (Discover Weekly, artist radios, etc.) cannot be "
                    "imported. Use a playlist you created under this Spotify account."
                )
            response.raise_for_status()
            payload = response.json()
            items.extend(payload.get("items", []))
            url = payload.get("next")
        return items


def extract_playlist_id(location: str) -> str:
    location = location.strip()
    if re.fullmatch(r"[A-Za-z0-9]{22}", location):
        return location
    match = re.search(r"playlist[:/]([A-Za-z0-9]{22})", location)
    if match:
        return match.group(1)
    raise ValueError(f"Could not parse Spotify playlist id from {location}")


def extract_playlist_track(entry: dict) -> dict | None:
    """Normalize Spotify playlist entries from legacy /tracks and new /items APIs."""
    track = entry.get("track")
    if isinstance(track, dict):
        return track
    inner = entry.get("item")
    if isinstance(inner, dict) and inner.get("type") == "track":
        return inner
    return None


class SpotifyPlaylistSourceReader:
    kind = SourceKind.SPOTIFY_PLAYLIST
    API_CHUNK_SIZE = 50

    def __init__(self, soundnet: ExternalTrackAnalysisPort | None = None):
        self._soundnet = soundnet

    def _resolve_access_token(self, source: LibrarySource) -> tuple[SpotifyClient, str]:
        client_id = source.config.get("client_id")
        client_secret = source.config.get("client_secret")
        access_token = source.config.get("access_token")
        refresh_token = source.config.get("refresh_token")
        if not client_id or not client_secret:
            raise ValueError("Spotify source config requires client_id and client_secret")
        client = SpotifyClient(client_id, client_secret)
        if refresh_token:
            token_payload = client.refresh_access_token(refresh_token)
            access_token = token_payload["access_token"]
        if not access_token:
            raise ValueError("Spotify source requires access_token or refresh_token in config")
        return client, access_token

    def _collect_pending_tracks(self, entries: list[dict]) -> list[tuple[dict, str]]:
        pending: list[tuple[dict, str]] = []
        for item in entries:
            if item.get("is_local"):
                continue
            track = extract_playlist_track(item)
            if not track or track.get("is_local"):
                continue
            spotify_id = track.get("id")
            if not spotify_id:
                continue
            pending.append((track, spotify_id))
        return pending

    def _yield_candidates(
        self,
        client: SpotifyClient,
        access_token: str,
        pending: list[tuple[dict, str]],
    ):
        for offset in range(0, len(pending), self.API_CHUNK_SIZE):
            chunk = pending[offset : offset + self.API_CHUNK_SIZE]
            track_ids = [spotify_id for _, spotify_id in chunk]
            api_tracks = client.get_tracks(access_token, track_ids)
            audio_features = client.try_get_audio_features(access_token, track_ids)
            soundnet_by_id: dict[str, dict] = {}
            if self._soundnet:
                for track, spotify_id in chunk:
                    api_track = api_tracks.get(spotify_id)
                    artists = ", ".join(
                        artist.get("name", "") for artist in track.get("artists", [])
                    )
                    title = (api_track or {}).get("name") or track.get("name")
                    extra_probe = merge_track_metadata(
                        playlist_track=track,
                        api_track=api_track,
                        audio_features=audio_features.get(spotify_id),
                    )
                    if has_analysis_metadata(extra_probe):
                        continue
                    result = fetch_external_analysis(
                        self._soundnet,
                        spotify_id=spotify_id,
                        isrc=str(extra_probe.get("isrc")) if extra_probe.get("isrc") else None,
                        title=title,
                        artist=artists or None,
                    )
                    if result.ok and result.data:
                        soundnet_by_id[spotify_id] = result.data

            for track, spotify_id in chunk:
                api_track = api_tracks.get(spotify_id)
                features = audio_features.get(spotify_id)
                soundnet = soundnet_by_id.get(spotify_id)
                artists = ", ".join(artist.get("name", "") for artist in track.get("artists", []))
                album = (api_track or {}).get("album") or track.get("album") or {}
                extra = merge_track_metadata(
                    playlist_track=track,
                    api_track=api_track,
                    audio_features=features,
                )
                if soundnet:
                    extra = merge_soundnet_metadata(extra, soundnet)
                bpm: float | None = None
                musical_key: str | None = None
                energy: float | None = None
                if soundnet:
                    bpm, musical_key, energy = analysis_from_soundnet(soundnet)
                elif features:
                    bpm, musical_key, energy = analysis_from_audio_features(features)
                if energy is not None:
                    extra["spotify_energy"] = energy
                yield TrackCandidate(
                    uri=f"spotify:track:{spotify_id}",
                    title=(api_track or {}).get("name") or track.get("name"),
                    artist=artists or None,
                    album=album.get("name"),
                    duration_seconds=((api_track or track).get("duration_ms") or 0) / 1000.0,
                    source_fingerprint=f"spotify:{spotify_id}",
                    bpm=bpm,
                    musical_key=musical_key,
                    extra=extra,
                )

    def discover(self, source: LibrarySource):
        client, access_token = self._resolve_access_token(source)
        playlist_id = extract_playlist_id(source.location)
        playlist_entries = client.get_playlist_tracks(access_token, playlist_id)
        pending = self._collect_pending_tracks(playlist_entries)
        yield from self._yield_candidates(client, access_token, pending)


class SpotifyLikedSourceReader(SpotifyPlaylistSourceReader):
    kind = SourceKind.SPOTIFY_LIKED

    def discover(self, source: LibrarySource):
        client, access_token = self._resolve_access_token(source)
        saved_entries = client.get_saved_tracks(access_token)
        pending = self._collect_pending_tracks(saved_entries)
        yield from self._yield_candidates(client, access_token, pending)
