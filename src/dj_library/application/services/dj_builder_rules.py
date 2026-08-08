"""DJ set/crate builder rules: genre BPM bands, energy, and transition scoring."""

from __future__ import annotations

from typing import Any, Literal

from dj_library.application.services.mix_evaluation import evaluate_track_transition
from dj_library.application.services.pitch_notation import bpm_relationship
from dj_library.application.services.track_display import track_camelot, track_energy
from dj_library.domain.entities import Crate, Track

GenreKey = Literal["house", "techno", "hip_hop", "drum_and_bass", "open_format"]

GENRE_BPM_PROFILES: dict[str, tuple[float, float]] = {
    "house": (120.0, 130.0),
    "techno": (125.0, 145.0),
    "hip_hop": (70.0, 105.0),
    "drum_and_bass": (165.0, 180.0),
}

BEGINNER_CRATE_BPM_SPREAD = 10.0
ENERGY_CLIFF_THRESHOLD = 0.35

ENERGY_FOCUS_WINDOWS: dict[str, tuple[float, float]] = {
    "low": (0.0, 0.45),
    "medium": (0.35, 0.65),
    "high": (0.55, 1.0),
    "mixed": (0.0, 1.0),
}

GENRE_ALIASES: dict[str, set[str]] = {
    "house": {"house", "deep house", "tech house", "progressive house"},
    "techno": {"techno", "minimal techno", "melodic techno"},
    "hip_hop": {"hip hop", "hip-hop", "hip_hop", "rap", "trap"},
    "drum_and_bass": {"drum and bass", "drum & bass", "drum_and_bass", "dnb", "jungle"},
}


def resolve_energy_window(energy_focus: str | None) -> tuple[float | None, float | None]:
    if not energy_focus or energy_focus == "mixed":
        return None, None
    return ENERGY_FOCUS_WINDOWS.get(energy_focus, (None, None))


def _normalize_genre(value: str | None) -> str | None:
    if not value:
        return None
    return value.strip().lower().replace("_", " ")


def track_matches_genre(track: Track, genre: str | None) -> bool:
    if not genre:
        return True
    track_genre = _normalize_genre(track.genre)
    if not track_genre:
        return False
    normalized = _normalize_genre(genre)
    if not normalized:
        return True
    aliases = GENRE_ALIASES.get(genre, {normalized.replace("_", " ")})
    return track_genre in aliases or normalized.replace("_", " ") in track_genre


def track_in_energy_window(
    track: Track, energy_min: float | None, energy_max: float | None
) -> bool:
    if energy_min is None and energy_max is None:
        return True
    energy = track_energy(track)
    if energy is None:
        return False
    if energy_min is not None and energy < energy_min:
        return False
    if energy_max is not None and energy > energy_max:
        return False
    return True


def track_matches_crate_feel(track: Track, crate: Crate) -> bool:
    bpm_min, bpm_max = resolve_crate_bpm_window(crate)
    energy_min, energy_max = resolve_energy_window(crate.energy_focus)

    if bpm_min is not None or bpm_max is not None:
        if not track_in_bpm_window(track, bpm_min, bpm_max):
            return False
    if not track_in_energy_window(track, energy_min, energy_max):
        return False
    return True


def score_track_for_crate(track: Track, crate: Crate) -> float:
    if not track_matches_crate_feel(track, crate):
        return 0.0

    score = 0.5
    bpm_min, bpm_max = resolve_crate_bpm_window(crate)
    bpm = track.effective_bpm
    if bpm is not None and bpm_min is not None and bpm_max is not None:
        midpoint = (bpm_min + bpm_max) / 2
        spread = max(bpm_max - bpm_min, 1.0)
        score += max(0.0, 0.25 * (1.0 - abs(bpm - midpoint) / spread))

    energy = track_energy(track)
    energy_min, energy_max = resolve_energy_window(crate.energy_focus)
    if energy is not None and energy_min is not None and energy_max is not None:
        midpoint = (energy_min + energy_max) / 2
        spread = max(energy_max - energy_min, 0.1)
        score += max(0.0, 0.2 * (1.0 - abs(energy - midpoint) / spread))

    if track_matches_genre(track, crate.genre):
        score += 0.15
    if track_camelot(track):
        score += 0.1
    return min(score, 1.0)


def resolve_combined_bpm_window(crates: list[Crate]) -> tuple[float | None, float | None]:
    mins: list[float] = []
    maxes: list[float] = []
    for crate in crates:
        bpm_min, bpm_max = resolve_crate_bpm_window(crate)
        if bpm_min is not None:
            mins.append(bpm_min)
        if bpm_max is not None:
            maxes.append(bpm_max)
    if not mins and not maxes:
        return None, None
    return (min(mins) if mins else None, max(maxes) if maxes else None)


def collect_crate_pool_track_ids(crates: list[Crate]) -> set[int]:
    pool: set[int] = set()
    for crate in crates:
        for entry in crate.tracks:
            pool.add(entry.track_id)
    return pool


def find_matching_tracks_for_crate(
    tracks: list[Track],
    crate: Crate,
    *,
    exclude_ids: set[int] | None = None,
    limit: int = 50,
) -> list[Track]:
    excluded = exclude_ids or set()
    scored: list[tuple[float, Track]] = []
    for track in tracks:
        if track.id in excluded:
            continue
        fit = score_track_for_crate(track, crate)
        if fit > 0:
            scored.append((fit, track))
    scored.sort(key=lambda item: (-item[0], item[1].title))
    return [track for _, track in scored[:limit]]


def resolve_crate_bpm_window(crate: Crate) -> tuple[float | None, float | None]:
    if crate.bpm_min is not None and crate.bpm_max is not None:
        return crate.bpm_min, crate.bpm_max
    if crate.bpm_min is not None:
        return crate.bpm_min, crate.bpm_min + BEGINNER_CRATE_BPM_SPREAD
    if crate.bpm_max is not None:
        return crate.bpm_max - BEGINNER_CRATE_BPM_SPREAD, crate.bpm_max
    if crate.genre and crate.genre in GENRE_BPM_PROFILES:
        return GENRE_BPM_PROFILES[crate.genre]
    return None, None


def track_in_bpm_window(track: Track, bpm_min: float | None, bpm_max: float | None) -> bool:
    bpm = track.effective_bpm
    if bpm is None:
        return False
    if bpm_min is not None and bpm < bpm_min:
        return False
    if bpm_max is not None and bpm > bpm_max:
        return False
    return True


def energy_delta(a: Track, b: Track) -> float | None:
    ea = track_energy(a)
    eb = track_energy(b)
    if ea is None or eb is None:
        return None
    return abs(eb - ea)


def _bpm_relationship_score(relationship: str | None) -> float:
    return {
        "same": 1.0,
        "close": 0.85,
        "half_time": 0.75,
        "double_time": 0.75,
        "large_jump": 0.2,
        None: 0.4,
    }.get(relationship, 0.4)


def _transition_status_score(status: str) -> float:
    return {"good": 1.0, "unknown": 0.5, "warn": 0.15}.get(status, 0.4)


def score_next_track(
    anchor: Track,
    candidate: Track,
    *,
    bpm_min: float | None = None,
    bpm_max: float | None = None,
) -> float:
    transition = evaluate_track_transition(anchor, candidate)
    harmonic = _transition_status_score(transition["status"])
    bpm_rel = transition.get("bpm_relationship")
    bpm_score = _bpm_relationship_score(bpm_rel)

    delta = energy_delta(anchor, candidate)
    if delta is None:
        energy_score = 0.5
    else:
        energy_score = max(0.0, 1.0 - (delta / ENERGY_CLIFF_THRESHOLD))

    window_bonus = 0.0
    if bpm_min is not None or bpm_max is not None:
        if track_in_bpm_window(candidate, bpm_min, bpm_max):
            window_bonus = 0.1

    return harmonic * 0.4 + bpm_score * 0.3 + energy_score * 0.3 + window_bonus


def evaluate_set_health(
    tracks: list[Track],
    *,
    bpm_min: float | None = None,
    bpm_max: float | None = None,
    beginner_spread: float = BEGINNER_CRATE_BPM_SPREAD,
) -> dict[str, Any]:
    bpms = [t.effective_bpm for t in tracks if t.effective_bpm is not None]
    energies = [track_energy(t) for t in tracks]
    known_energies = [e for e in energies if e is not None]

    bpm_spread: dict[str, Any] = {
        "min": min(bpms) if bpms else None,
        "max": max(bpms) if bpms else None,
        "delta": (max(bpms) - min(bpms)) if len(bpms) >= 2 else None,
        "count_with_bpm": len(bpms),
    }

    target_min, target_max = bpm_min, bpm_max
    if target_min is None and target_max is None and bpm_spread["delta"] is not None:
        target_max = bpm_spread["max"]
        target_min = (target_max or 0) - beginner_spread

    bpm_window_ok = True
    if bpm_spread["delta"] is not None and target_min is not None and target_max is not None:
        bpm_window_ok = bpm_spread["min"] >= target_min and bpm_spread["max"] <= target_max
    elif bpm_spread["delta"] is not None:
        bpm_window_ok = bpm_spread["delta"] <= beginner_spread

    energy_cliffs: list[dict[str, Any]] = []
    large_bpm_jumps: list[dict[str, Any]] = []
    for index in range(1, len(tracks)):
        prev_track = tracks[index - 1]
        track = tracks[index]
        delta = energy_delta(prev_track, track)
        if delta is not None and delta >= ENERGY_CLIFF_THRESHOLD:
            energy_cliffs.append(
                {
                    "position": index,
                    "from_track_id": prev_track.id,
                    "to_track_id": track.id,
                    "energy_delta": round(delta, 3),
                }
            )
        transition = evaluate_track_transition(prev_track, track)
        if transition.get("bpm_relationship") == "large_jump":
            large_bpm_jumps.append(
                {
                    "position": index,
                    "from_track_id": prev_track.id,
                    "to_track_id": track.id,
                    "from_bpm": transition.get("from_bpm"),
                    "to_bpm": transition.get("to_bpm"),
                    "hint": transition.get("transition_hint"),
                }
            )

    warnings: list[str] = []
    if not bpm_window_ok and bpm_spread["delta"] is not None:
        warnings.append(
            f"BPM spread is {bpm_spread['delta']:.0f} — consider staying within "
            f"~{beginner_spread:.0f} BPM for smoother beatmatching."
        )
    if large_bpm_jumps:
        warnings.append(
            f"{len(large_bpm_jumps)} large BPM jump(s) — try breakdowns, echo-outs, or half/double-time mixes."
        )
    if energy_cliffs:
        warnings.append(
            f"{len(energy_cliffs)} energy cliff(s) — arrange by energy, not BPM alone."
        )

    return {
        "bpm_spread": bpm_spread,
        "bpm_window_ok": bpm_window_ok,
        "bpm_target": {"min": target_min, "max": target_max},
        "energy_cliffs": energy_cliffs,
        "large_bpm_jumps": large_bpm_jumps,
        "warnings": warnings,
        "track_count": len(tracks),
        "tracks_with_key": sum(1 for t in tracks if track_camelot(t)),
    }
