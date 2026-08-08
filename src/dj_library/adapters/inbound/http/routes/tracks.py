from fastapi import APIRouter, Depends, Query, status

from dj_library.adapters.inbound.http.dependencies import EditorCtx, UowFactory, get_container
from dj_library.adapters.inbound.http.schemas import (
    AnalyzeMissingResponse,
    TrackPageResponse,
    TrackResponse,
    UserMetadataPatchRequest,
)
from dj_library.application.models import TrackQuery, UserMetadataPatch
from dj_library.application.services.usage import enforce_harmonic_discovery
from dj_library.application.use_cases.compatible_tracks import ListCompatibleTracks
from dj_library.bootstrap.container import Container
from dj_library.application.use_cases.analyze_missing import AnalyzeMissingTracks
from dj_library.application.use_cases.tracks import (
    AnalyzeTrack,
    GetTrack,
    ListTracks,
    UpdateUserMetadata,
)

router = APIRouter(prefix="/tracks", tags=["tracks"])


@router.get("", response_model=TrackPageResponse)
def list_tracks(
    uow_factory: UowFactory,
    search: str | None = None,
    source_id: int | None = None,
    available: bool | None = None,
    bpm_min: float | None = None,
    bpm_max: float | None = None,
    key: str | None = None,
    has_analysis: bool | None = None,
    sort_by: str = Query(default="artist", pattern="^(artist|title|bpm|energy|imported_at)$"),
    sort_dir: str = Query(default="asc", pattern="^(asc|desc)$"),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
):
    tracks, total = ListTracks(uow_factory).execute(
        TrackQuery(
            search=search,
            source_id=source_id,
            available=available,
            bpm_min=bpm_min,
            bpm_max=bpm_max,
            key=key,
            has_analysis=has_analysis,
            sort_by=sort_by,
            sort_dir=sort_dir,
            limit=limit,
            offset=offset,
        )
    )
    return TrackPageResponse(
        items=[TrackResponse.from_domain(track) for track in tracks],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/analyze-missing", response_model=AnalyzeMissingResponse)
def analyze_missing_tracks(
    context: EditorCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
    limit: int = Query(default=50, ge=1, le=100),
):
    return AnalyzeMissingTracks(
        uow_factory=uow_factory,
        analyzer_registry=container.analyzer_registry,
        analyzer_name=container.settings.analyzer,
        external_track_analysis=container.external_track_analysis,
    ).execute(limit=limit)


@router.get("/{track_id}/compatible", response_model=list[TrackResponse])
def compatible_tracks(
    track_id: int,
    uow_factory: UowFactory,
    bpm_tolerance: float = Query(default=6.0, ge=0, le=20),
    limit: int = Query(default=20, ge=1, le=100),
):
    with uow_factory() as uow:
        enforce_harmonic_discovery(uow)
    tracks = ListCompatibleTracks(uow_factory).execute(
        track_id,
        bpm_tolerance=bpm_tolerance,
        limit=limit,
    )
    return [TrackResponse.from_domain(track) for track in tracks]


@router.get("/{track_id}", response_model=TrackResponse)
def get_track(track_id: int, uow_factory: UowFactory):
    return TrackResponse.from_domain(GetTrack(uow_factory).execute(track_id))


@router.post("/{track_id}/analyze", response_model=TrackResponse)
def analyze_track(
    track_id: int,
    context: EditorCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    track = AnalyzeTrack(
        uow_factory=uow_factory,
        analyzer_registry=container.analyzer_registry,
        analyzer_name=container.settings.analyzer,
        external_track_analysis=container.external_track_analysis,
    ).execute(track_id)
    return TrackResponse.from_domain(track)


@router.patch("/{track_id}/metadata", response_model=TrackResponse)
def patch_metadata(
    track_id: int,
    request: UserMetadataPatchRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    supplied = set(request.model_fields_set)
    patch = UserMetadataPatch(
        rating=request.rating,
        energy_override=request.energy_override,
        bpm_override=request.bpm_override,
        key_override=request.key_override,
        tags=request.tags,
        notes=request.notes,
        supplied_fields=supplied,
    )
    track = UpdateUserMetadata(uow_factory).execute(track_id, patch)
    return TrackResponse.from_domain(track)
