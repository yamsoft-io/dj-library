from fastapi import APIRouter, Depends, status

from dj_library.adapters.inbound.http.dependencies import EditorCtx, UowFactory, get_container
from dj_library.adapters.inbound.http.schemas import (
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthResponse,
    PlaylistCreateRequest,
    PlaylistPatchRequest,
    PlaylistOptimizeResponse,
    PlaylistReorderRequest,
    PlaylistResponse,
    PlaylistTrackAddRequest,
    PlaylistTrackNotesRequest,
    SetHealthResponse,
)
from dj_library.application.use_cases.auth import (
    AuthenticateUser,
    RegisterUser,
    issue_access_token,
    resolve_workspace_role,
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
from dj_library.application.use_cases.workspace_members import EnsureUserWorkspaceMembership
from dj_library.application.use_cases.set_health import GetSetHealth
from dj_library.bootstrap.container import Container

router = APIRouter(prefix="/playlists", tags=["playlists"])


@router.get("", response_model=list[PlaylistResponse])
def list_playlists(uow_factory: UowFactory):
    return [
        PlaylistResponse.from_domain(item)
        for item in ListPlaylists(uow_factory).execute()
    ]


@router.post("", response_model=PlaylistResponse, status_code=status.HTTP_201_CREATED)
def create_playlist(request: PlaylistCreateRequest, context: EditorCtx, uow_factory: UowFactory):
    crate_ids = request.crate_ids or ([request.crate_id] if request.crate_id else [])
    playlist = CreatePlaylist(uow_factory).execute(
        request.name,
        request.description,
        crate_id=crate_ids[0] if crate_ids else request.crate_id,
        crate_ids=crate_ids,
    )
    return PlaylistResponse.from_domain(playlist)


@router.get("/{playlist_id}", response_model=PlaylistResponse)
def get_playlist(playlist_id: int, uow_factory: UowFactory):
    return PlaylistResponse.from_domain(GetPlaylist(uow_factory).execute(playlist_id))


@router.patch("/{playlist_id}", response_model=PlaylistResponse)
def patch_playlist(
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
def delete_playlist(playlist_id: int, context: EditorCtx, uow_factory: UowFactory):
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
def optimize_playlist_order(playlist_id: int, context: EditorCtx, uow_factory: UowFactory):
    track_ids = OptimizePlaylistOrder(uow_factory).execute(playlist_id)
    return PlaylistOptimizeResponse(track_ids=track_ids)


@router.get("/{playlist_id}/health", response_model=SetHealthResponse)
def playlist_health(playlist_id: int, uow_factory: UowFactory):
    return SetHealthResponse.model_validate(GetSetHealth(uow_factory).execute(playlist_id))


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


auth_router = APIRouter(prefix="/auth", tags=["auth"])


@auth_router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(request: AuthRegisterRequest, container: Container = Depends(get_container)):
    uow_factory = container.uow_factory
    user = RegisterUser(uow_factory, container.settings.auth_password_salt).execute(
        request.email,
        request.password,
        request.workspace_name,
    )
    token = issue_access_token(
        uow_factory,
        user_id=user.id or 0,
        workspace_id=user.workspace_id,
        secret=container.settings.jwt_secret,
        algorithm=container.settings.jwt_algorithm,
        expire_minutes=container.settings.jwt_expire_minutes,
    )
    role = resolve_workspace_role(uow_factory, user.id or 0, user.workspace_id)
    return AuthResponse(
        access_token=token,
        user_id=user.id or 0,
        workspace_id=user.workspace_id,
        email=user.email,
        role=role,
    )


@auth_router.post("/login", response_model=AuthResponse)
def login(request: AuthLoginRequest, container: Container = Depends(get_container)):
    uow_factory = container.uow_factory
    user = AuthenticateUser(uow_factory, container.settings.auth_password_salt).execute(
        request.email, request.password
    )
    EnsureUserWorkspaceMembership(uow_factory).execute(user.id or 0, user.workspace_id)
    token = issue_access_token(
        uow_factory,
        user_id=user.id or 0,
        workspace_id=user.workspace_id,
        secret=container.settings.jwt_secret,
        algorithm=container.settings.jwt_algorithm,
        expire_minutes=container.settings.jwt_expire_minutes,
    )
    role = resolve_workspace_role(uow_factory, user.id or 0, user.workspace_id)
    return AuthResponse(
        access_token=token,
        user_id=user.id or 0,
        workspace_id=user.workspace_id,
        email=user.email,
        role=role,
    )
