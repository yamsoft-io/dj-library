from pathlib import Path

from dj_library.application.use_cases.imports import CreateImportJob, RunImportJob
from dj_library.application.use_cases.sources import CreateSource
from dj_library.bootstrap.container import build_container
from dj_library.bootstrap.settings import Settings
from dj_library.domain.enums import SourceKind


def test_import_job_runs_and_deduplicates_by_hash(tmp_path: Path):
    music_a = tmp_path / "a"
    music_b = tmp_path / "b"
    music_a.mkdir()
    music_b.mkdir()
    (music_a / "track.mp3").write_bytes(b"same-content")
    (music_b / "copy.mp3").write_bytes(b"same-content")

    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        analyzer="basic",
        auto_create_schema=True,
    )
    container = build_container(settings)
    create_source = CreateSource(container.uow_factory)
    source_a = create_source.execute(
        name="A", kind=SourceKind.LOCAL_FOLDER, location=str(music_a), config={}
    )
    source_b = create_source.execute(
        name="B", kind=SourceKind.LOCAL_FOLDER, location=str(music_b), config={}
    )

    runner = RunImportJob(
        uow_factory=container.uow_factory,
        source_registry=container.source_registry,
        analyzer_registry=container.analyzer_registry,
        content_hasher=container.content_hasher,
        analyzer_name="basic",
    )
    first = CreateImportJob(container.uow_factory, 100).execute(
        source_id=source_a.id, analyze=False
    )
    first = runner.execute(first.id)
    assert first.inserted == 1

    second = CreateImportJob(container.uow_factory, 100).execute(
        source_id=source_b.id, analyze=False
    )
    second = runner.execute(second.id)
    assert second.linked == 1

    with container.uow_factory() as uow:
        tracks, total = uow.tracks.list(__import__(
            "dj_library.application.models", fromlist=["TrackQuery"]
        ).TrackQuery(limit=10))
    assert total == 1
    assert len(tracks[0].locations) == 2


def test_rescan_refreshes_seen_locations_and_marks_removed_files_unavailable(tmp_path: Path):
    music = tmp_path / "music"
    music.mkdir()
    audio = music / "track.mp3"
    audio.write_bytes(b"content")
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'reconcile.db'}",
        analyzer="basic",
        auto_create_schema=True,
    )
    container = build_container(settings)
    source = CreateSource(container.uow_factory).execute(
        name="Library", kind=SourceKind.LOCAL_FOLDER, location=str(music), config={}
    )
    runner = RunImportJob(
        uow_factory=container.uow_factory,
        source_registry=container.source_registry,
        analyzer_registry=container.analyzer_registry,
        content_hasher=container.content_hasher,
        analyzer_name="basic",
    )

    first = CreateImportJob(container.uow_factory, 100).execute(
        source_id=source.id, analyze=False
    )
    assert runner.execute(first.id).inserted == 1

    second = CreateImportJob(container.uow_factory, 100).execute(
        source_id=source.id, analyze=False
    )
    assert runner.execute(second.id).skipped == 1
    with container.uow_factory() as uow:
        track = uow.tracks.find_by_location(audio.resolve().as_uri())
        assert track.locations[0].available is True

    audio.unlink()
    third = CreateImportJob(container.uow_factory, 100).execute(
        source_id=source.id, analyze=False
    )
    runner.execute(third.id)
    with container.uow_factory() as uow:
        track = uow.tracks.find_by_location(audio.resolve().as_uri())
        assert track.locations[0].available is False
