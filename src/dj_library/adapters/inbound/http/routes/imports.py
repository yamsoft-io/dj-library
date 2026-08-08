from fastapi import APIRouter, Depends, status

from dj_library.adapters.inbound.http.dependencies import EditorCtx, UowFactory, get_container
from dj_library.adapters.inbound.http.schemas import ImportJobCreateRequest, ImportJobResponse
from dj_library.application.use_cases.imports import (
    CreateImportJob,
    GetImportJob,
    ListImportJobs,
    RunImportJob,
)
from dj_library.bootstrap.container import Container

router = APIRouter(prefix="/import-jobs", tags=["import jobs"])


@router.post("", response_model=ImportJobResponse, status_code=status.HTTP_202_ACCEPTED)
def create_import_job(
    request: ImportJobCreateRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    job = CreateImportJob(
        uow_factory,
        container.settings.default_batch_size,
    ).execute(
        source_id=request.source_id,
        analyze=request.analyze,
        dry_run=request.dry_run,
        batch_size=request.batch_size,
    )
    run_sync = request.run_sync
    if not run_sync and container.settings.spotify_import_run_sync:
        with uow_factory() as uow:
            source = uow.sources.get(request.source_id)
            if source and source.kind.value in ("spotify_playlist", "spotify_liked"):
                run_sync = True
    if run_sync:
        job = RunImportJob(
            uow_factory=uow_factory,
            source_registry=container.source_registry,
            analyzer_registry=container.analyzer_registry,
            content_hasher=container.content_hasher,
            analyzer_name=container.settings.analyzer,
            external_track_analysis=container.external_track_analysis,
        ).execute(job.id)
    return ImportJobResponse.from_domain(job)


@router.get("", response_model=list[ImportJobResponse])
def list_import_jobs(
    uow_factory: UowFactory,
    limit: int = 100,
    offset: int = 0,
):
    return [
        ImportJobResponse.from_domain(job)
        for job in ListImportJobs(uow_factory).execute(limit, offset)
    ]


@router.get("/{job_id}", response_model=ImportJobResponse)
def get_import_job(job_id: int, uow_factory: UowFactory):
    return ImportJobResponse.from_domain(GetImportJob(uow_factory).execute(job_id))
