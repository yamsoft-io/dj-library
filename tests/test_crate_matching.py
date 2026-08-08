from dj_library.application.services.dj_builder_rules import (
    find_matching_tracks_for_crate,
    resolve_combined_bpm_window,
    resolve_energy_window,
    score_track_for_crate,
    track_matches_crate_feel,
)
from dj_library.domain.entities import Crate, Track, TrackAnalysis


def _track(
    track_id: int,
    *,
    bpm: float | None = None,
    energy: float | None = None,
    genre: str | None = None,
) -> Track:
    track = Track(id=track_id, title=f"Track {track_id}", artist="Artist", genre=genre)
    if bpm is not None or energy is not None:
        track.analyses.append(
            TrackAnalysis(pipeline="test", pipeline_version="1", bpm=bpm, energy=energy)
        )
    return track


def test_resolve_energy_window():
    assert resolve_energy_window("low") == (0.0, 0.45)
    assert resolve_energy_window("mixed") == (None, None)


def test_track_matches_crate_feel_bpm_and_energy():
    crate = Crate(
        name="Peak",
        workspace_id=1,
        bpm_min=125.0,
        bpm_max=130.0,
        energy_focus="high",
    )
    assert track_matches_crate_feel(_track(1, bpm=128.0, energy=0.8), crate)
    assert not track_matches_crate_feel(_track(2, bpm=128.0, energy=0.2), crate)
    assert not track_matches_crate_feel(_track(3, bpm=140.0, energy=0.8), crate)


def test_score_track_for_crate_prefers_center_of_window():
    crate = Crate(name="House", workspace_id=1, bpm_min=120.0, bpm_max=130.0, energy_focus="medium")
    center = _track(1, bpm=125.0, energy=0.5, genre="house")
    edge = _track(2, bpm=120.0, energy=0.35, genre="techno")
    assert score_track_for_crate(center, crate) > score_track_for_crate(edge, crate)


def test_find_matching_tracks_for_crate():
    crate = Crate(name="House", workspace_id=1, bpm_min=120.0, bpm_max=130.0, energy_focus="medium")
    tracks = [
        _track(1, bpm=125.0, energy=0.5),
        _track(2, bpm=170.0, energy=0.9),
        _track(3, bpm=128.0, energy=0.55),
    ]
    matches = find_matching_tracks_for_crate(tracks, crate, limit=5)
    assert {t.id for t in matches} == {1, 3}


def test_resolve_combined_bpm_window():
    crates = [
        Crate(name="A", workspace_id=1, bpm_min=120.0, bpm_max=130.0),
        Crate(name="B", workspace_id=1, bpm_min=125.0, bpm_max=145.0),
    ]
    assert resolve_combined_bpm_window(crates) == (120.0, 145.0)
