from fastapi import APIRouter, Depends, Query, status

from dj_library.adapters.inbound.http.dependencies import EditorCtx, UowFactory
from dj_library.adapters.inbound.http.schemas import (
    CrateAutoFillRequest,
    CrateCreateRequest,
    CrateCreateSetRequest,
    CratePatchRequest,
    CrateResponse,
    CrateTrackAddRequest,
    PlaylistResponse,
    TrackResponse,
)
from dj_library.application.use_cases.crates import (
    AddTrackToCrate,
    AutoFillCrate,
    CreateCrate,
    CreateSetFromCrate,
    CreateSetFromCrates,
    DeleteCrate,
    GetCrate,
    ListCrates,
    PreviewCrateMatches,
    RemoveTrackFromCrate,
    UpdateCrate,
)

router = APIRouter(prefix="/crates", tags=["crates"])


@router.get("/hidden-gems", response_model=list[TrackResponse], deprecated=True, include_in_schema=False)
def hidden_gems_deprecated(uow_factory: UowFactory, limit: int = Query(10, le=50)):
    from dj_library.application.use_cases.crate_suggestions import ListHiddenGems

    tracks = ListHiddenGems(uow_factory).execute(limit=limit)
    return [TrackResponse.from_domain(t) for t in tracks]


@router.get("/stale", response_model=list[TrackResponse], deprecated=True, include_in_schema=False)
def stale_tracks_deprecated(uow_factory: UowFactory, days: int = Query(90), limit: int = Query(20, le=50)):
    from dj_library.application.use_cases.crate_suggestions import ListStaleTracks

    tracks = ListStaleTracks(uow_factory).execute(days=days, limit=limit)
    return [TrackResponse.from_domain(t) for t in tracks]


@router.get("", response_model=list[CrateResponse])
def list_crates(uow_factory: UowFactory):
    return [CrateResponse.from_domain(item) for item in ListCrates(uow_factory).execute()]


@router.post("", response_model=CrateResponse, status_code=status.HTTP_201_CREATED)
def create_crate(request: CrateCreateRequest, context: EditorCtx, uow_factory: UowFactory):
    crate = CreateCrate(uow_factory).execute(
        request.name,
        description=request.description,
        genre=request.genre,
        bpm_min=request.bpm_min,
        bpm_max=request.bpm_max,
        energy_focus=request.energy_focus,
    )
    return CrateResponse.from_domain(crate)


@router.get("/{crate_id}", response_model=CrateResponse)
def get_crate(crate_id: int, uow_factory: UowFactory):
    return CrateResponse.from_domain(GetCrate(uow_factory).execute(crate_id))


@router.patch("/{crate_id}", response_model=CrateResponse)
def patch_crate(
    crate_id: int,
    request: CratePatchRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    supplied = set(request.model_fields_set)
    crate = UpdateCrate(uow_factory).execute(
        crate_id,
        name=request.name,
        description=request.description,
        genre=request.genre,
        bpm_min=request.bpm_min,
        bpm_max=request.bpm_max,
        energy_focus=request.energy_focus,
        supplied_fields=supplied,
    )
    return CrateResponse.from_domain(crate)


@router.delete("/{crate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_crate(crate_id: int, context: EditorCtx, uow_factory: UowFactory):
    DeleteCrate(uow_factory).execute(crate_id)


@router.post("/{crate_id}/tracks", response_model=CrateResponse)
def add_crate_track(
    crate_id: int,
    request: CrateTrackAddRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    crate = AddTrackToCrate(uow_factory).execute(crate_id, request.track_id, request.notes)
    return CrateResponse.from_domain(crate)


@router.delete("/{crate_id}/tracks/{track_id}", response_model=CrateResponse)
def remove_crate_track(
    crate_id: int, track_id: int, context: EditorCtx, uow_factory: UowFactory
):
    crate = RemoveTrackFromCrate(uow_factory).execute(crate_id, track_id)
    return CrateResponse.from_domain(crate)


@router.get("/{crate_id}/matching-tracks", response_model=list[TrackResponse])
def matching_tracks(crate_id: int, uow_factory: UowFactory, limit: int = Query(30, le=100)):
    tracks = PreviewCrateMatches(uow_factory).execute(crate_id, limit=limit)
    return [TrackResponse.from_domain(t) for t in tracks]


@router.post("/{crate_id}/auto-fill", response_model=CrateResponse)
def auto_fill_crate(
    crate_id: int,
    request: CrateAutoFillRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    crate = AutoFillCrate(uow_factory).execute(crate_id, limit=request.limit)
    return CrateResponse.from_domain(crate)


@router.post("/{crate_id}/create-set", response_model=PlaylistResponse, status_code=status.HTTP_201_CREATED)
def create_set_from_crate(
    crate_id: int,
    request: CrateCreateSetRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    playlist = CreateSetFromCrate(uow_factory).execute(crate_id, name=request.name)
    return PlaylistResponse.from_domain(playlist)
