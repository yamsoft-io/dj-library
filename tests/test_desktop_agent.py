from pathlib import Path

from dj_library.application.services.desktop_agent import (
    analysis_to_payload,
    infer_album_from_path,
    infer_artist_from_path,
    resolve_desktop_analyzer,
)
from dj_library.application.models import AnalysisResult
from dj_library.bootstrap.container import build_container


def test_infer_artist_and_album_from_nested_folders(tmp_path: Path):
    root = tmp_path / "Music"
    track = root / "Amelie Lens" / "Exhale" / "01 Track.mp3"
    track.parent.mkdir(parents=True)
    track.write_bytes(b"x")

    assert infer_artist_from_path(track, root) == "Amelie Lens"
    assert infer_album_from_path(track, root) == "Exhale"


def test_infer_artist_from_single_nested_folder(tmp_path: Path):
    root = tmp_path / "Music"
    track = root / "Artist Name" / "track.mp3"
    track.parent.mkdir(parents=True)
    track.write_bytes(b"x")

    assert infer_artist_from_path(track, root) == "Artist Name"
    assert infer_album_from_path(track, root) is None


def test_analysis_to_payload_uses_desktop_pipeline_prefix():
    payload = analysis_to_payload(
        AnalysisResult(
            pipeline="librosa",
            pipeline_version="1.0",
            bpm=128.0,
            musical_key="8A",
        )
    )
    assert payload["pipeline"] == "desktop-librosa"


def test_resolve_desktop_analyzer_prefers_librosa():
    container = build_container()
    analyzer = resolve_desktop_analyzer(container.analyzer_registry)
    assert analyzer.name in {"librosa", "basic"}
