from datetime import datetime

from fastapi import APIRouter, status
from pydantic import BaseModel, Field

from dj_library.adapters.inbound.http.dependencies import AuthenticatedCtx, EditorCtx, UowFactory
from dj_library.application.use_cases.playlists import CreatePlaylistVersion
from dj_library.application.use_cases.tier2_features import (
    CreateEvent,
    CreateSetFromTemplate,
    CreateSetTemplate,
    GetCrowdAnalytics,
    ListEvents,
    ListSetTemplates,
    RecordSetPerformance,
    SuggestTracksForTemplate,
)

router = APIRouter(tags=["tier2"])


class PerformanceTrackInput(BaseModel):
    track_id: int
    position: int = 0
    crowd_response: str = "neutral"
    notes: str | None = None


class RecordPerformanceRequest(BaseModel):
    tracks: list[PerformanceTrackInput]
    event_name: str | None = None
    event_id: int | None = None
    performed_at: datetime | None = None
    notes: str | None = None


class CreateVersionRequest(BaseModel):
    version_label: str | None = None
    drop_skipped: bool = False
    performance_id: int | None = None


class SetTemplateCreateRequest(BaseModel):
    name: str
    description: str | None = None
    duration_minutes: int
    genre_constraints: list[str] = Field(default_factory=list)
    target_track_count: int | None = None
    energy_profile: dict = Field(default_factory=dict)


class EventCreateRequest(BaseModel):
    name: str
    venue: str | None = None
    date: datetime | None = None
    duration_minutes: int | None = None
    genre_constraints: list[str] = Field(default_factory=list)
    template_id: int | None = None
    playlist_id: int | None = None


@router.get("/analytics/crowd")
def crowd_analytics(uow_factory: UowFactory):
    return GetCrowdAnalytics(uow_factory).execute()


@router.post("/playlists/{playlist_id}/performances", status_code=status.HTTP_201_CREATED)
def record_performance(
    playlist_id: int,
    request: RecordPerformanceRequest,
    context: AuthenticatedCtx,
    uow_factory: UowFactory,
):
    return RecordSetPerformance(uow_factory).execute(
        context.user_id or 0,
        playlist_id,
        [t.model_dump() for t in request.tracks],
        event_name=request.event_name,
        event_id=request.event_id,
        performed_at=request.performed_at,
        notes=request.notes,
    )


@router.post("/playlists/{playlist_id}/versions")
def create_version(
    playlist_id: int,
    request: CreateVersionRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    from dj_library.adapters.inbound.http.schemas import PlaylistResponse

    playlist = CreatePlaylistVersion(uow_factory).execute(
        playlist_id,
        version_label=request.version_label,
        drop_skipped=request.drop_skipped,
        performance_id=request.performance_id,
    )
    return PlaylistResponse.from_domain(playlist)


@router.get("/set-templates")
def list_templates(uow_factory: UowFactory):
    return ListSetTemplates(uow_factory).execute()


@router.post("/set-templates", status_code=status.HTTP_201_CREATED)
def create_template(request: SetTemplateCreateRequest, context: EditorCtx, uow_factory: UowFactory):
    return CreateSetTemplate(uow_factory).execute(**request.model_dump())


@router.post("/set-templates/{template_id}/create-set")
def create_set_from_template(template_id: int, context: EditorCtx, uow_factory: UowFactory):
    return CreateSetFromTemplate(uow_factory).execute(template_id)


@router.get("/set-templates/{template_id}/suggestions")
def template_suggestions(template_id: int, uow_factory: UowFactory, limit: int = 30):
    return SuggestTracksForTemplate(uow_factory).execute(template_id, limit=limit)


@router.get("/events")
def list_events(uow_factory: UowFactory):
    return ListEvents(uow_factory).execute()


@router.post("/events", status_code=status.HTTP_201_CREATED)
def create_event(request: EventCreateRequest, context: AuthenticatedCtx, uow_factory: UowFactory):
    return CreateEvent(uow_factory).execute(context.user_id or 0, **request.model_dump())
