import json
from pathlib import Path

import typer

from dj_library.application.models import ExportCommand
from dj_library.application.services.desktop_agent import resolve_desktop_analyzer, sync_folder_to_api
from dj_library.application.use_cases.exports import ExportLibrary
from dj_library.application.use_cases.imports import CreateImportJob, RunImportJob
from dj_library.application.use_cases.sources import CreateSource, ListSources
from dj_library.bootstrap.container import build_container
from dj_library.domain.enums import SourceKind

app = typer.Typer(no_args_is_help=True)
agent_app = typer.Typer(no_args_is_help=True)
app.add_typer(agent_app, name="agent")


@app.command("init-db")
def init_db():
    build_container()
    typer.echo("Database schema is ready")


@app.command("source-add")
def source_add(
    name: str = typer.Option(...),
    kind: SourceKind = typer.Option(...),
    location: str = typer.Option(...),
    config: str = typer.Option("{}", help="JSON configuration"),
):
    container = build_container()
    source = CreateSource(container.uow_factory).execute(
        name=name,
        kind=kind,
        location=location,
        config=json.loads(config),
    )
    typer.echo(f"source_id={source.id}")


@app.command("source-list")
def source_list():
    container = build_container()
    for source in ListSources(container.uow_factory).execute():
        typer.echo(f"{source.id}\t{source.kind.value}\t{source.name}\t{source.location}")


@app.command("import-source")
def import_source(
    source_id: int,
    analyze: bool = True,
    dry_run: bool = False,
    batch_size: int | None = None,
    run_now: bool = typer.Option(False, help="Process in this command instead of the worker"),
):
    container = build_container()
    job = CreateImportJob(
        container.uow_factory,
        container.settings.default_batch_size,
    ).execute(
        source_id=source_id,
        analyze=analyze,
        dry_run=dry_run,
        batch_size=batch_size,
    )
    typer.echo(f"job_id={job.id} status={job.status.value}")
    if run_now:
        job = RunImportJob(
            uow_factory=container.uow_factory,
            source_registry=container.source_registry,
            analyzer_registry=container.analyzer_registry,
            content_hasher=container.content_hasher,
            analyzer_name=container.settings.analyzer,
            external_track_analysis=container.external_track_analysis,
        ).execute(job.id)
        typer.echo(
            f"status={job.status.value} discovered={job.discovered} inserted={job.inserted} "
            f"updated={job.updated} linked={job.linked} skipped={job.skipped} failed={job.failed}"
        )


@app.command("export")
def export_library(
    format: str = typer.Option("rekordbox_xml"),
    destination: Path = typer.Option(Path("./exports/rekordbox.xml")),
    playlist_name: str = typer.Option("DJ Library Copilot"),
    source_id: int | None = typer.Option(None),
):
    container = build_container()
    result = ExportLibrary(
        container.uow_factory,
        container.exporter_registry,
    ).execute(
        ExportCommand(
            format=format,
            destination=destination,
            playlist_name=playlist_name,
            source_id=source_id,
        )
    )
    typer.echo(str(result.resolve()))


@agent_app.command("sync")
def agent_sync(
    folder: Path = typer.Option(..., exists=True, file_okay=False, dir_okay=True),
    api_url: str = typer.Option("http://127.0.0.1:8000"),
    token: str = typer.Option(..., help="Workspace JWT from /api/v1/auth/login"),
    device_id: str | None = typer.Option(None),
    device_name: str | None = typer.Option(None),
    recursive: bool = typer.Option(True),
):
    container = build_container()
    analyzer = resolve_desktop_analyzer(container.analyzer_registry)

    def on_progress(done: int, total: int, totals: dict):
        typer.echo(
            f"progress={done}/{total} inserted={totals['inserted']} "
            f"updated={totals['updated']} linked={totals['linked']} failed={totals['failed']}"
        )

    totals = sync_folder_to_api(
        folder=folder,
        api_url=api_url,
        token=token,
        analyzer=analyzer,
        device_id=device_id,
        device_name=device_name,
        recursive=recursive,
        on_progress=on_progress,
    )
    typer.echo(
        "sync_complete "
        f"discovered={totals['discovered']} inserted={totals['inserted']} "
        f"updated={totals['updated']} linked={totals['linked']} failed={totals['failed']}"
    )
    for error in totals["errors"][:20]:
        typer.echo(f"error={error}")


if __name__ == "__main__":
    app()
