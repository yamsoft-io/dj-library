import time

import typer

from dj_library.application.use_cases.imports import ClaimNextImportJob, RunImportJob
from dj_library.bootstrap.container import build_container

app = typer.Typer(no_args_is_help=True)


@app.callback()
def main():
    """Process queued bulk-import jobs."""


@app.command("run")
def run_worker(
    once: bool = typer.Option(False, help="Process at most one job"),
    poll_seconds: float = typer.Option(2.0, min=0.1),
):
    container = build_container()
    runner = RunImportJob(
        uow_factory=container.uow_factory,
        source_registry=container.source_registry,
        analyzer_registry=container.analyzer_registry,
        content_hasher=container.content_hasher,
        analyzer_name=container.settings.analyzer,
        external_track_analysis=container.external_track_analysis,
    )
    while True:
        job = ClaimNextImportJob(container.uow_factory).execute()
        if job is None:
            if once:
                return
            time.sleep(poll_seconds)
            continue
        completed = runner.execute(job.id)
        typer.echo(
            f"job={completed.id} status={completed.status.value} "
            f"discovered={completed.discovered} failed={completed.failed}"
        )
        if once:
            return


@app.command("sync-spotify")
def sync_spotify_all():
    """Queue import jobs for all workspaces with auto-sync Spotify sources."""
    container = build_container()
    from dj_library.application.use_cases.notifications import RunSpotifySyncAllWorkspaces

    result = RunSpotifySyncAllWorkspaces(container.uow_factory).execute()
    typer.echo(f"queued_jobs={result['queued_jobs']}")


if __name__ == "__main__":
    app()
