from fastapi import APIRouter, Depends

from dj_library.adapters.inbound.http.dependencies import UowFactory, get_container
from dj_library.adapters.inbound.http.schemas import PlaylistResponse, SharedPlaylistResponse, TrackResponse
from dj_library.application.use_cases.playlists import GetSharedPlaylist
from dj_library.application.use_cases.tracks import GetTrack
from dj_library.bootstrap.container import Container

router = APIRouter(prefix="/shared", tags=["shared"])


@router.get("/{share_token}", response_model=SharedPlaylistResponse)
def get_shared_playlist(
    share_token: str,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    playlist = GetSharedPlaylist(uow_factory).execute(share_token)
    tracks = []
    for entry in sorted(playlist.tracks, key=lambda item: item.position):
        track = GetTrack(container.uow_factory).execute(entry.track_id)
        tracks.append(TrackResponse.from_domain(track))
    return SharedPlaylistResponse(
        name=playlist.name,
        description=playlist.description,
        tracks=tracks,
    )


@router.get("/{share_token}/meta", response_model=PlaylistResponse)
def get_shared_playlist_meta(share_token: str, uow_factory: UowFactory):
    playlist = GetSharedPlaylist(uow_factory).execute(share_token)
    return PlaylistResponse.from_domain(playlist)
