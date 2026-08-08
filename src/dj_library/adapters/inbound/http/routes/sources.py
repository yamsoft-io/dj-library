from fastapi import APIRouter, Depends, File, UploadFile, status

from dj_library.adapters.inbound.http.dependencies import EditorCtx, UowFactory, get_container
from dj_library.bootstrap.container import Container
from dj_library.adapters.inbound.http.schemas import SourceCreateRequest, SourcePatchRequest, SourceResponse
from dj_library.application.use_cases.sources import CreateSource, GetSource, ListSources, UpdateSource
from dj_library.domain.enums import SourceKind

router = APIRouter(prefix="/sources", tags=["sources"])


@router.post("", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
def create_source(
    request: SourceCreateRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    config = dict(request.config)
    if request.kind.value in ("spotify_playlist", "spotify_liked"):
        config.setdefault("client_id", container.settings.spotify_client_id)
        config.setdefault("client_secret", container.settings.spotify_client_secret)
    source = CreateSource(uow_factory).execute(
        name=request.name,
        kind=request.kind,
        location=request.location,
        config=config,
        enabled=request.enabled,
    )
    return SourceResponse.from_domain(source)


@router.get("", response_model=list[SourceResponse])
def list_sources(uow_factory: UowFactory):
    return [SourceResponse.from_domain(source) for source in ListSources(uow_factory).execute()]


@router.post("/upload/rekordbox-xml", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
async def upload_rekordbox_xml(
    context: EditorCtx,
    uow_factory: UowFactory,
    file: UploadFile = File(...),
    name: str | None = None,
):
    import tempfile
    from pathlib import Path

    suffix = Path(file.filename or "collection.xml").suffix or ".xml"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    source = CreateSource(uow_factory).execute(
        name=name or (file.filename or "rekordbox import"),
        kind=SourceKind.REKORDBOX_XML,
        location=tmp_path,
        config={},
        enabled=True,
    )
    return SourceResponse.from_domain(source)


@router.post("/upload/itunes-xml", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
async def upload_itunes_xml(
    context: EditorCtx,
    uow_factory: UowFactory,
    file: UploadFile = File(...),
    name: str | None = None,
):
    import tempfile
    from pathlib import Path

    suffix = Path(file.filename or "Library.xml").suffix or ".xml"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    source = CreateSource(uow_factory).execute(
        name=name or (file.filename or "iTunes import"),
        kind=SourceKind.ITUNES_XML,
        location=tmp_path,
        config={},
        enabled=True,
    )
    return SourceResponse.from_domain(source)


@router.post("/upload/csv-manifest", response_model=SourceResponse, status_code=status.HTTP_201_CREATED)
async def upload_csv_manifest(
    context: EditorCtx,
    uow_factory: UowFactory,
    file: UploadFile = File(...),
    name: str | None = None,
):
    import tempfile
    from pathlib import Path

    suffix = Path(file.filename or "manifest.csv").suffix or ".csv"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name
    source = CreateSource(uow_factory).execute(
        name=name or (file.filename or "CSV import"),
        kind=SourceKind.CSV_MANIFEST,
        location=tmp_path,
        config={},
        enabled=True,
    )
    return SourceResponse.from_domain(source)


@router.get("/{source_id}", response_model=SourceResponse)
def get_source(source_id: int, uow_factory: UowFactory):
    return SourceResponse.from_domain(GetSource(uow_factory).execute(source_id))


@router.patch("/{source_id}", response_model=SourceResponse)
def patch_source(
    source_id: int,
    request: SourcePatchRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
):
    source = UpdateSource(uow_factory).execute(
        source_id,
        name=request.name,
        location=request.location,
        config=request.config,
        enabled=request.enabled,
        supplied_fields=set(request.model_fields_set),
    )
    return SourceResponse.from_domain(source)
