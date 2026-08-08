from fastapi import APIRouter, Query

from dj_library.adapters.inbound.http.dependencies import UowFactory
from dj_library.adapters.inbound.http.schemas import TrackResponse
from dj_library.application.use_cases.crate_suggestions import (
    ListHiddenGems,
    ListStaleTracks,
    SuggestTracksForSet,
)

router = APIRouter(prefix="/dig", tags=["dig"])


@router.get("/hidden-gems", response_model=list[TrackResponse])
def hidden_gems(uow_factory: UowFactory, limit: int = Query(10, le=50)):
    tracks = ListHiddenGems(uow_factory).execute(limit=limit)
    return [TrackResponse.from_domain(t) for t in tracks]


@router.get("/stale", response_model=list[TrackResponse])
def stale_tracks(uow_factory: UowFactory, days: int = Query(90), limit: int = Query(20, le=50)):
    tracks = ListStaleTracks(uow_factory).execute(days=days, limit=limit)
    return [TrackResponse.from_domain(t) for t in tracks]


@router.get("/sets/{playlist_id}/suggestions", response_model=list[TrackResponse])
def dig_set_suggestions(playlist_id: int, uow_factory: UowFactory, limit: int = Query(5, le=20)):
    tracks = SuggestTracksForSet(uow_factory).execute(playlist_id, limit=limit)
    return [TrackResponse.from_domain(t) for t in tracks]
