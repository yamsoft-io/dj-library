from fastapi import APIRouter, Depends, Query

from dj_library.adapters.inbound.http.dependencies import UowFactory, get_container
from dj_library.adapters.inbound.http.schemas import (
    CamelotWheelResponse,
    MixGuideResponse,
    TransitionBatchRequest,
    TransitionResultResponse,
)
from dj_library.application.services.mix_evaluation import (
    DEFAULT_BPM_TOLERANCE_PERCENT,
    camelot_wheel,
    evaluate_track_transition,
    mix_guide,
)
from dj_library.application.services.track_display import track_camelot
from dj_library.bootstrap.container import Container
from dj_library.domain.exceptions import NotFoundError

router = APIRouter(prefix="/mix", tags=["mix"])


@router.get("/guide", response_model=MixGuideResponse)
def get_mix_guide(
    container: Container = Depends(get_container),
    bpm_tolerance: float = Query(default=DEFAULT_BPM_TOLERANCE_PERCENT, ge=0, le=20),
):
    return MixGuideResponse.model_validate(mix_guide(bpm_tolerance_percent=bpm_tolerance))


@router.get("/camelot-wheel", response_model=CamelotWheelResponse)
def get_camelot_wheel(
    uow_factory: UowFactory,
    key: str | None = None,
    track_id: int | None = None,
):
    active_key = key
    if track_id is not None:
        with uow_factory() as uow:
            track = uow.tracks.get(track_id)
            if not track:
                raise NotFoundError(f"Track {track_id} was not found")
            active_key = track_camelot(track)
    return CamelotWheelResponse.model_validate(camelot_wheel(active_key=active_key))


@router.post("/transitions", response_model=list[TransitionResultResponse])
def evaluate_transitions(
    request: TransitionBatchRequest,
    uow_factory: UowFactory,
    bpm_tolerance: float = Query(default=DEFAULT_BPM_TOLERANCE_PERCENT, ge=0, le=20),
):
    results: list[TransitionResultResponse] = []
    with uow_factory() as uow:
        for pair in request.pairs:
            from_track = uow.tracks.get(pair.from_track_id)
            to_track = uow.tracks.get(pair.to_track_id)
            if not from_track:
                raise NotFoundError(f"Track {pair.from_track_id} was not found")
            if not to_track:
                raise NotFoundError(f"Track {pair.to_track_id} was not found")
            evaluated = evaluate_track_transition(
                from_track,
                to_track,
                bpm_tolerance_percent=bpm_tolerance,
            )
            results.append(
                TransitionResultResponse(
                    from_track_id=pair.from_track_id,
                    to_track_id=pair.to_track_id,
                    **evaluated,
                )
            )
    return results
