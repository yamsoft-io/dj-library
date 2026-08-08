import secrets

import httpx
from fastapi import APIRouter, Depends, Query

from dj_library.adapters.inbound.http.dependencies import get_container
from dj_library.adapters.inbound.http.schemas import (
    SpotifyAuthUrlResponse,
    SpotifyPlaylistSummary,
    SpotifyPlaylistsRequest,
    SpotifyStatusResponse,
    SpotifyTokenResponse,
)
from dj_library.adapters.outbound.sources.spotify_playlist import SpotifyClient
from dj_library.bootstrap.container import Container
from dj_library.domain.exceptions import ValidationError

router = APIRouter(prefix="/spotify", tags=["spotify"])


@router.get("/status", response_model=SpotifyStatusResponse)
def spotify_status(container: Container = Depends(get_container)):
    configured = bool(
        container.settings.spotify_client_id and container.settings.spotify_client_secret
    )
    return SpotifyStatusResponse(
        configured=configured,
        redirect_uri=container.settings.spotify_redirect_uri,
    )


@router.get("/auth-url", response_model=SpotifyAuthUrlResponse)
def spotify_auth_url(container: Container = Depends(get_container)):
    if not container.settings.spotify_client_id:
        raise ValidationError("Spotify client id is not configured")
    state = secrets.token_urlsafe(16)
    client = SpotifyClient(
        container.settings.spotify_client_id,
        container.settings.spotify_client_secret,
    )
    url = client.build_authorize_url(container.settings.spotify_redirect_uri, state)
    return SpotifyAuthUrlResponse(url=url, state=state)


@router.get("/callback", response_model=SpotifyTokenResponse)
def spotify_callback(
    code: str = Query(...),
    container: Container = Depends(get_container),
):
    if not container.settings.spotify_client_id:
        raise ValidationError("Spotify client id is not configured")
    client = SpotifyClient(
        container.settings.spotify_client_id,
        container.settings.spotify_client_secret,
    )
    try:
        payload = client.exchange_code(code, container.settings.spotify_redirect_uri)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc
    return SpotifyTokenResponse(
        access_token=payload["access_token"],
        refresh_token=payload.get("refresh_token"),
        expires_in=payload.get("expires_in"),
    )


@router.post("/playlists", response_model=list[SpotifyPlaylistSummary])
def spotify_playlists(
    request: SpotifyPlaylistsRequest,
    container: Container = Depends(get_container),
):
    if not container.settings.spotify_client_id:
        raise ValidationError("Spotify client id is not configured")
    client = SpotifyClient(
        container.settings.spotify_client_id,
        container.settings.spotify_client_secret,
    )
    try:
        token_payload = client.refresh_access_token(request.refresh_token)
        access_token = token_payload["access_token"]
        me = client.get_me(access_token)
        my_id = me.get("id") or ""
        summaries: list[SpotifyPlaylistSummary] = []
        for playlist in client.list_my_playlists(access_token):
            owner = playlist.get("owner") or {}
            owner_id = owner.get("id") or ""
            if owner_id != my_id:
                continue
            external_urls = playlist.get("external_urls") or {}
            summaries.append(
                SpotifyPlaylistSummary(
                    id=playlist.get("id") or "",
                    name=playlist.get("name") or playlist.get("id") or "Playlist",
                    owner_id=owner_id,
                    owner_name=owner.get("display_name"),
                    track_count=(playlist.get("tracks") or {}).get("total"),
                    url=external_urls.get("spotify"),
                )
            )
        return summaries
    except httpx.HTTPStatusError as exc:
        raise ValidationError(f"Spotify API error: {exc.response.text}") from exc
