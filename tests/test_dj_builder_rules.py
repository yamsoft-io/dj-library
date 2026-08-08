from dj_library.application.services.dj_builder_rules import (
    evaluate_set_health,
    resolve_crate_bpm_window,
    score_next_track,
)
from dj_library.application.services.pitch_notation import bpm_relationship
from dj_library.domain.entities import Crate, Track


def _track(track_id: int, bpm: float | None = None, energy: float | None = None) -> Track:
    from dj_library.domain.entities import TrackAnalysis

    track = Track(id=track_id, title=f"Track {track_id}", artist="Artist")
    if bpm is not None or energy is not None:
        track.analyses.append(
            TrackAnalysis(
                pipeline="test",
                pipeline_version="1",
                bpm=bpm,
                energy=energy,
            )
        )
    return track


def test_bpm_relationship_same():
    assert bpm_relationship(128.0, 130.0) == "same"


def test_bpm_relationship_close():
    assert bpm_relationship(120.0, 128.0) == "close"


def test_bpm_relationship_half_double():
    assert bpm_relationship(70.0, 140.0) == "double_time"
    assert bpm_relationship(140.0, 70.0) == "half_time"
    assert bpm_relationship(87.0, 174.0) == "double_time"


def test_bpm_relationship_large_jump():
    assert bpm_relationship(100.0, 160.0) == "large_jump"


def test_resolve_crate_bpm_window_genre():
    crate = Crate(name="House", workspace_id=1, genre="house")
    assert resolve_crate_bpm_window(crate) == (120.0, 130.0)


def test_resolve_crate_bpm_window_explicit():
    crate = Crate(name="Custom", workspace_id=1, bpm_min=122.0, bpm_max=128.0)
    assert resolve_crate_bpm_window(crate) == (122.0, 128.0)


def test_score_next_track_prefers_compatible():
    anchor = _track(1, bpm=128.0, energy=0.5)
    good = _track(2, bpm=129.0, energy=0.52)
    bad = _track(3, bpm=170.0, energy=0.9)
    assert score_next_track(anchor, good) > score_next_track(anchor, bad)


def test_evaluate_set_health_warnings():
    tracks = [
        _track(1, bpm=120.0, energy=0.3),
        _track(2, bpm=145.0, energy=0.9),
    ]
    health = evaluate_set_health(tracks, bpm_min=120.0, bpm_max=130.0)
    assert health["bpm_window_ok"] is False
    assert health["large_bpm_jumps"]
    assert health["warnings"]
