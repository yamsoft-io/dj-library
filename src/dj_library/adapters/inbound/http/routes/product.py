from fastapi import APIRouter, Query, status

from dj_library.adapters.inbound.http.dependencies import AuthenticatedCtx, UowFactory
from dj_library.adapters.inbound.http.schemas import (
    EnergyArcResponse,
    NotificationResponse,
    SetHealthResponse,
    TrackResponse,
)
from dj_library.application.use_cases.balance_energy import BalancePlaylistEnergy
from dj_library.application.use_cases.crate_suggestions import (
    ListHiddenGems,
    ListStaleTracks,
    SuggestTracksForSet,
)
from dj_library.application.use_cases.notifications import (
    ListNotifications,
    MarkNotificationRead,
    SyncSpotifySources,
)
from dj_library.application.use_cases.set_energy import GetPlaylistEnergyArc
from dj_library.application.use_cases.set_health import GetSetHealth
from dj_library.adapters.inbound.http.schemas import PlaylistOptimizeResponse

router = APIRouter(tags=["product"])


@router.get("/playlists/{playlist_id}/energy-arc", response_model=EnergyArcResponse)
def playlist_energy_arc(playlist_id: int, uow_factory: UowFactory):
    return EnergyArcResponse.model_validate(
        GetPlaylistEnergyArc(uow_factory).execute(playlist_id)
    )


@router.post("/playlists/{playlist_id}/balance-energy", response_model=PlaylistOptimizeResponse)
def balance_playlist_energy(playlist_id: int, uow_factory: UowFactory):
    track_ids = BalancePlaylistEnergy(uow_factory).execute(playlist_id)
    return PlaylistOptimizeResponse(track_ids=track_ids)


@router.get("/playlists/{playlist_id}/suggestions", response_model=list[TrackResponse])
def set_suggestions(playlist_id: int, uow_factory: UowFactory, limit: int = Query(5, le=20)):
    tracks = SuggestTracksForSet(uow_factory).execute(playlist_id, limit=limit)
    return [TrackResponse.from_domain(t) for t in tracks]


@router.get("/sets/{playlist_id}/suggestions", response_model=list[TrackResponse])
def set_suggestions_alias(playlist_id: int, uow_factory: UowFactory, limit: int = Query(5, le=20)):
    tracks = SuggestTracksForSet(uow_factory).execute(playlist_id, limit=limit)
    return [TrackResponse.from_domain(t) for t in tracks]


@router.get("/playlists/{playlist_id}/health", response_model=SetHealthResponse)
def playlist_health(playlist_id: int, uow_factory: UowFactory):
    return SetHealthResponse.model_validate(GetSetHealth(uow_factory).execute(playlist_id))


@router.get("/notifications", response_model=list[NotificationResponse])
def list_notifications(
    uow_factory: UowFactory,
    limit: int = Query(50, le=100),
    unread_only: bool = False,
):
    items = ListNotifications(uow_factory).execute(limit=limit, unread_only=unread_only)
    return [
        NotificationResponse(
            id=n.id,
            kind=n.kind,
            title=n.title,
            body=n.body,
            read=n.read,
            created_at=n.created_at,
        )
        for n in items
    ]


@router.post("/notifications/{notification_id}/read", status_code=status.HTTP_204_NO_CONTENT)
def mark_notification_read(notification_id: int, uow_factory: UowFactory):
    MarkNotificationRead(uow_factory).execute(notification_id)


@router.post("/spotify/sync")
def sync_spotify_sources(uow_factory: UowFactory):
    return SyncSpotifySources(uow_factory).execute()
