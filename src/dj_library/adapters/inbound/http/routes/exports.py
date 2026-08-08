import re
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse

from dj_library.adapters.inbound.http.dependencies import EditorCtx, UowFactory, get_container
from dj_library.adapters.inbound.http.schemas import ExportRequest, ExportResponse
from dj_library.application.models import ExportCommand
from dj_library.application.use_cases.exports import ExportLibrary
from dj_library.bootstrap.container import Container
from dj_library.domain.exceptions import NotFoundError, ValidationError

router = APIRouter(prefix="/exports", tags=["exports"])

_SAFE_FILENAME = re.compile(r"^[a-zA-Z0-9._-]+$")


def _export_dir(container: Container) -> Path:
    return Path(container.settings.export_dir).expanduser().resolve()


def _resolve_export_path(container: Container, destination: Path) -> Path:
    export_dir = _export_dir(container)
    path = destination.expanduser()
    if not path.is_absolute():
        path = export_dir / path
    resolved = path.resolve()
    if not resolved.is_relative_to(export_dir):
        raise ValidationError("Export destination must stay within the export directory")
    return resolved


@router.post("", response_model=ExportResponse)
def export_library(
    request: ExportRequest,
    context: EditorCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    destination = _resolve_export_path(container, Path(request.destination))
    destination.parent.mkdir(parents=True, exist_ok=True)
    path = ExportLibrary(
        uow_factory,
        container.exporter_registry,
    ).execute(
        ExportCommand(
            format=request.format,
            destination=destination,
            playlist_name=request.playlist_name,
            source_id=request.source_id,
            playlist_id=request.playlist_id,
        )
    )
    return ExportResponse(path=str(path.resolve()))


@router.get("/download/{filename}")
def download_export(filename: str, container: Container = Depends(get_container)):
    if not _SAFE_FILENAME.match(filename):
        raise ValidationError("Invalid export filename")
    export_dir = _export_dir(container)
    path = (export_dir / filename).resolve()
    if not path.is_file() or not path.is_relative_to(export_dir):
        raise NotFoundError(f"Export file not found: {filename}")
    media_type = "application/xml" if filename.endswith(".xml") else "application/octet-stream"
    return FileResponse(path, filename=filename, media_type=media_type)
