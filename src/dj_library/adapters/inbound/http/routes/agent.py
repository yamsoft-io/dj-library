from fastapi import APIRouter, status

from dj_library.adapters.inbound.http.dependencies import EditorCtx, UowFactory
from dj_library.adapters.inbound.http.schemas import DesktopSyncRequest, DesktopSyncResponse
from dj_library.application.use_cases.agent_sync import (
    DesktopAnalysisPayload,
    DesktopSyncTrackPayload,
    SyncDesktopTracks,
)

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post("/sync", response_model=DesktopSyncResponse, status_code=status.HTTP_200_OK)
def sync_desktop_tracks(
    request: DesktopSyncRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    result = SyncDesktopTracks(uow_factory).execute(
        device_id=request.device_id,
        device_name=request.device_name,
        source_name=request.source_name,
        tracks=[
            DesktopSyncTrackPayload(
                content_hash=item.content_hash,
                local_path=item.local_path,
                title=item.title,
                artist=item.artist,
                album=item.album,
                genre=item.genre,
                duration_seconds=item.duration_seconds,
                analysis=(
                    DesktopAnalysisPayload(
                        pipeline=item.analysis.pipeline,
                        pipeline_version=item.analysis.pipeline_version,
                        bpm=item.analysis.bpm,
                        bpm_confidence=item.analysis.bpm_confidence,
                        musical_key=item.analysis.musical_key,
                        key_confidence=item.analysis.key_confidence,
                        loudness_db=item.analysis.loudness_db,
                        energy=item.analysis.energy,
                        duration_seconds=item.analysis.duration_seconds,
                    )
                    if item.analysis
                    else None
                ),
                external_metadata=item.external_metadata,
            )
            for item in request.tracks
        ],
    )
    return DesktopSyncResponse.model_validate(result)
