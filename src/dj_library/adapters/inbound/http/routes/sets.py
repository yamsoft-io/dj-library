from fastapi import APIRouter, status

from dj_library.adapters.inbound.http.dependencies import EditorCtx, UowFactory
from dj_library.adapters.inbound.http.schemas import (
    CreateSetFromCratesRequest,
    PlaylistCreateRequest,
    PlaylistCratesRequest,
    PlaylistOptimizeResponse,
    PlaylistPatchRequest,
    PlaylistReorderRequest,
    PlaylistResponse,
    PlaylistTrackAddRequest,
    PlaylistTrackNotesRequest,
    SetCratePoolResponse,
    SetHealthResponse,
)
from dj_library.application.use_cases.crates import (
    CreateSetFromCrates,
    GetSetCratePool,
    LinkCratesToSet,
)
from dj_library.application.use_cases.playlist_enhancements import (
    OptimizePlaylistOrder,
    UpdatePlaylistTrackNotes,
)
from dj_library.application.use_cases.playlists import (
    AddTrackToPlaylist,
    CreatePlaylist,
    DeletePlaylist,
    DisablePlaylistSharing,
    EnablePlaylistSharing,
    GetPlaylist,
    ListPlaylists,
    RemoveTrackFromPlaylist,
    ReorderPlaylistTracks,
    UpdatePlaylist,
)
from dj_library.application.use_cases.set_health import GetSetHealth

router = APIRouter(prefix="/sets", tags=["sets"])


@router.get("", response_model=list[PlaylistResponse])
def list_sets(uow_factory: UowFactory):
    return [
        PlaylistResponse.from_domain(item)
        for item in ListPlaylists(uow_factory).execute()
    ]


@router.post("", response_model=PlaylistResponse, status_code=status.HTTP_201_CREATED)
def create_set(request: PlaylistCreateRequest, context: EditorCtx, uow_factory: UowFactory):
    crate_ids = request.crate_ids or ([request.crate_id] if request.crate_id else [])
    playlist = CreatePlaylist(uow_factory).execute(
        request.name,
        request.description,
        crate_id=crate_ids[0] if crate_ids else request.crate_id,
        crate_ids=crate_ids,
    )
    return PlaylistResponse.from_domain(playlist)


@router.post("/from-crates", response_model=PlaylistResponse, status_code=status.HTTP_201_CREATED)
def create_set_from_crates(
    request: CreateSetFromCratesRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    playlist = CreateSetFromCrates(uow_factory).execute(
        request.crate_ids,
        name=request.name,
        description=request.description,
    )
    return PlaylistResponse.from_domain(playlist)


@router.get("/{playlist_id}", response_model=PlaylistResponse)
def get_set(playlist_id: int, uow_factory: UowFactory):
    return PlaylistResponse.from_domain(GetPlaylist(uow_factory).execute(playlist_id))


@router.patch("/{playlist_id}", response_model=PlaylistResponse)
def patch_set(
    playlist_id: int,
    request: PlaylistPatchRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    supplied = set(request.model_fields_set)
    playlist = UpdatePlaylist(uow_factory).execute(
        playlist_id,
        name=request.name,
        description=request.description,
        supplied_fields=supplied,
    )
    return PlaylistResponse.from_domain(playlist)


@router.delete("/{playlist_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_set(playlist_id: int, context: EditorCtx, uow_factory: UowFactory):
    DeletePlaylist(uow_factory).execute(playlist_id)


@router.post("/{playlist_id}/tracks", response_model=PlaylistResponse)
def add_track(
    playlist_id: int,
    request: PlaylistTrackAddRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    playlist = AddTrackToPlaylist(uow_factory).execute(
        playlist_id, request.track_id, request.notes
    )
    return PlaylistResponse.from_domain(playlist)


@router.delete("/{playlist_id}/tracks/{track_id}", response_model=PlaylistResponse)
def remove_track(playlist_id: int, track_id: int, context: EditorCtx, uow_factory: UowFactory):
    playlist = RemoveTrackFromPlaylist(uow_factory).execute(playlist_id, track_id)
    return PlaylistResponse.from_domain(playlist)


@router.patch("/{playlist_id}/tracks/{track_id}", response_model=PlaylistResponse)
def update_track_notes(
    playlist_id: int,
    track_id: int,
    request: PlaylistTrackNotesRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    UpdatePlaylistTrackNotes(uow_factory).execute(playlist_id, track_id, request.notes)
    return PlaylistResponse.from_domain(GetPlaylist(uow_factory).execute(playlist_id))


@router.post("/{playlist_id}/optimize-order", response_model=PlaylistOptimizeResponse)
def optimize_set_order(playlist_id: int, context: EditorCtx, uow_factory: UowFactory):
    track_ids = OptimizePlaylistOrder(uow_factory).execute(playlist_id)
    return PlaylistOptimizeResponse(track_ids=track_ids)


@router.patch("/{playlist_id}/tracks/reorder", response_model=PlaylistResponse)
def reorder_tracks(
    playlist_id: int,
    request: PlaylistReorderRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    playlist = ReorderPlaylistTracks(uow_factory).execute(playlist_id, request.track_ids)
    return PlaylistResponse.from_domain(playlist)


@router.post("/{playlist_id}/share", response_model=PlaylistResponse)
def enable_sharing(playlist_id: int, context: EditorCtx, uow_factory: UowFactory, regenerate: bool = False):
    playlist = EnablePlaylistSharing(uow_factory).execute(playlist_id, regenerate=regenerate)
    return PlaylistResponse.from_domain(playlist)


@router.post("/{playlist_id}/unshare", response_model=PlaylistResponse)
def disable_sharing(playlist_id: int, context: EditorCtx, uow_factory: UowFactory):
    playlist = DisablePlaylistSharing(uow_factory).execute(playlist_id)
    return PlaylistResponse.from_domain(playlist)


@router.get("/{playlist_id}/health", response_model=SetHealthResponse)
def set_health(playlist_id: int, uow_factory: UowFactory):
    return SetHealthResponse.model_validate(GetSetHealth(uow_factory).execute(playlist_id))


@router.get("/{playlist_id}/crate-pool", response_model=SetCratePoolResponse)
def set_crate_pool(playlist_id: int, uow_factory: UowFactory):
    return SetCratePoolResponse.model_validate(GetSetCratePool(uow_factory).execute(playlist_id))


@router.patch("/{playlist_id}/crates", response_model=PlaylistResponse)
def link_set_crates(
    playlist_id: int,
    request: PlaylistCratesRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    playlist = LinkCratesToSet(uow_factory).execute(playlist_id, request.crate_ids)
    return PlaylistResponse.from_domain(playlist)
