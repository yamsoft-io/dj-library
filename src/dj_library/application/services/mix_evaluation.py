"""Harmonic mixing rules and transition evaluation (single source of truth)."""

from __future__ import annotations

from typing import Any, Literal

from dj_library.application.services.pitch_notation import (
    CAMELOT_NUMBER_HUES,
    all_camelot_keys,
    bpm_compatible,
    bpm_relationship,
    camelot_compatible,
    compatible_camelot_codes,
)
from dj_library.application.services.track_display import track_camelot
from dj_library.domain.entities import Track

TransitionStatus = Literal["good", "warn", "unknown"]

DEFAULT_BPM_TOLERANCE_PERCENT = 6.0


def pitch_adjust_percent(from_bpm: float | None, to_bpm: float | None) -> float | None:
    if from_bpm is None or to_bpm is None or from_bpm <= 0:
        return None
    return ((to_bpm - from_bpm) / from_bpm) * 100


def format_pitch_hint(percent: float) -> str:
    rounded = round(percent, 1)
    if abs(rounded) < 0.05:
        return "BPM already matches"
    direction = "Raise" if rounded > 0 else "Lower"
    return f"{direction} pitch {abs(rounded):.1f}% to match BPM"


def evaluate_transition_values(
    *,
    from_bpm: float | None,
    from_camelot: str | None,
    to_bpm: float | None,
    to_camelot: str | None,
    bpm_tolerance_percent: float = DEFAULT_BPM_TOLERANCE_PERCENT,
) -> dict[str, Any]:
    key_ok: bool | None = None
    bpm_ok: bool | None = None

    if from_camelot and to_camelot:
        key_ok = camelot_compatible(from_camelot, to_camelot)
    if from_bpm and to_bpm:
        bpm_ok = bpm_compatible(from_bpm, to_bpm, bpm_tolerance_percent)

    rel = bpm_relationship(from_bpm, to_bpm, tolerance_percent=bpm_tolerance_percent)
    transition_hint = _transition_hint(rel, key_ok)

    if rel in {"half_time", "double_time"} and key_ok is not False:
        status = "good"
        bpm_ok = True
    elif key_ok is None and bpm_ok is None:
        status = "unknown"
    elif key_ok is False or (bpm_ok is False and rel == "large_jump"):
        status = "warn"
    else:
        status = "good"

    pitch_percent = pitch_adjust_percent(from_bpm, to_bpm)

    return {
        "status": status,
        "key_compatible": key_ok,
        "bpm_compatible": bpm_ok,
        "bpm_relationship": rel,
        "transition_hint": transition_hint,
        "pitch_adjust_percent": pitch_percent,
        "from_camelot": from_camelot,
        "to_camelot": to_camelot,
        "from_bpm": from_bpm,
        "to_bpm": to_bpm,
        "bpm_tolerance_percent": bpm_tolerance_percent,
    }


def _transition_hint(relationship: str | None, key_ok: bool | None) -> str | None:
    if relationship == "half_time":
        return "Half-time / double-time mix possible — same pulse subdivision"
    if relationship == "double_time":
        return "Double-time mix possible — same pulse subdivision"
    if relationship == "large_jump":
        return "Large BPM jump — consider breakdown, echo-out, or hard cut"
    if relationship == "close":
        return "Close BPM — small pitch adjustment should sound natural"
    if relationship == "same":
        return "BPM matches closely"
    return None


def evaluate_track_transition(
    from_track: Track,
    to_track: Track,
    *,
    bpm_tolerance_percent: float = DEFAULT_BPM_TOLERANCE_PERCENT,
) -> dict[str, Any]:
    result = evaluate_transition_values(
        from_bpm=from_track.effective_bpm,
        from_camelot=track_camelot(from_track),
        to_bpm=to_track.effective_bpm,
        to_camelot=track_camelot(to_track),
        bpm_tolerance_percent=bpm_tolerance_percent,
    )
    result["summary"] = transition_summary(result)
    return result


def transition_summary(result: dict[str, Any]) -> str:
    hint = result.get("transition_hint")
    if hint and result["status"] == "good":
        return hint
    status = result["status"]
    if status == "good":
        parts = []
        if result["key_compatible"]:
            parts.append("Camelot keys mix well")
        if result["bpm_compatible"]:
            parts.append(f"BPM within {result['bpm_tolerance_percent']:.0f}%")
        return " · ".join(parts) if parts else "Compatible transition"
    if status == "warn":
        issues = []
        if result["key_compatible"] is False:
            issues.append("keys are not on the same Camelot wheel neighbors")
        if result["bpm_compatible"] is False:
            pitch = result.get("pitch_adjust_percent")
            if pitch is not None and result["key_compatible"] is not False:
                issues.append(format_pitch_hint(pitch))
            else:
                issues.append(f"BPM differs by more than {result['bpm_tolerance_percent']:.0f}%")
        return " · ".join(issues) if issues else "May be harder to blend"
    return "Not enough BPM/key data to score this transition"


def mix_guide(*, bpm_tolerance_percent: float = DEFAULT_BPM_TOLERANCE_PERCENT) -> dict[str, Any]:
    tolerance = int(bpm_tolerance_percent) if bpm_tolerance_percent == int(bpm_tolerance_percent) else bpm_tolerance_percent
    return {
        "bpm_tolerance_percent": bpm_tolerance_percent,
        "camelot_rule": (
            "Keys are compatible on the Camelot wheel when they share the same code, "
            "swap major/minor (A↔B), or move to an adjacent number with the same letter."
        ),
        "features": [
            {
                "id": "transition",
                "title": "Mix column",
                "description": (
                    "Scores how smoothly one track can follow another using Camelot key "
                    f"compatibility and BPM within {tolerance}%."
                ),
                "reference_track": (
                    "In your set order, each row is compared to the track above it. "
                    "In the library, rows are compared to the ⚓ anchor track you selected."
                ),
            },
            {
                "id": "harmonic_matches",
                "title": "Harmonic matches filter",
                "description": (
                    "Narrows the library to tracks the server considers harmonically "
                    f"compatible with your last set track (same Camelot + BPM rules, "
                    f"{tolerance}% BPM tolerance)."
                ),
                "reference_track": "Always uses the ⚓ anchor track from your set.",
            },
            {
                "id": "suggest_next",
                "title": "Suggest next",
                "description": (
                    "Applies harmonic matching for your last set track, sorts by energy, "
                    f"and sets BPM to ±{tolerance}%."
                ),
                "reference_track": (
                    "Uses the track you selected with ⚓ in your set (or the last track added)."
                ),
            },
            {
                "id": "camelot_wheel",
                "title": "Camelot wheel",
                "description": (
                    "Shows your last track's key on the wheel. Compatible segments are "
                    "highlighted; click one to filter the library by that key."
                ),
                "reference_track": (
                    "Click ⚓ on any track in your set to anchor the wheel and suggestions. "
                    "Defaults to the last track you added."
                ),
            },
        ],
        "statuses": [
            {
                "id": "good",
                "label": "Compatible",
                "symbol": "✓",
                "description": "Camelot keys and BPM (when known) both pass the mixing rules.",
            },
            {
                "id": "warn",
                "label": "Caution",
                "symbol": "⚠",
                "description": "At least one known value (key or BPM) falls outside the mixing rules.",
            },
            {
                "id": "unknown",
                "label": "Unknown",
                "symbol": "—",
                "description": "Missing BPM and/or Camelot data on one or both tracks.",
            },
        ],
        "dj_tips": [
            {
                "id": "bpm_neighborhood",
                "title": "Stay in a BPM neighborhood",
                "body": (
                    "House ~120–130, Techno ~125–145, Hip-hop ~70–105, DnB ~165–180. "
                    "Beginners: dig a crate within ~10 BPM and arrange by energy."
                ),
            },
            {
                "id": "bpm_not_energy",
                "title": "BPM is not energy",
                "body": (
                    "Two tracks at 128 BPM can feel totally different. Use energy sorting "
                    "and the energy arc — not BPM alone — to shape the room."
                ),
            },
            {
                "id": "half_double",
                "title": "Half-time / double-time",
                "body": (
                    "70 BPM hip-hop and 140 BPM can share the same pulse. "
                    "87 BPM can mix with 174 BPM. We flag these as compatible transitions."
                ),
            },
            {
                "id": "large_jumps",
                "title": "Large BPM jumps",
                "body": (
                    "Use breakdowns, echo-outs, scratching, tempo-transition tracks, "
                    "or hard cuts when jumping BPM ranges."
                ),
            },
        ],
    }


def camelot_wheel(*, active_key: str | None) -> dict[str, Any]:
    normalized = active_key.strip().upper() if active_key else None
    compatible = compatible_camelot_codes(normalized) if normalized else set()
    slots = []
    for number in range(1, 13):
        hue = CAMELOT_NUMBER_HUES[number]
        for mode in ("A", "B"):
            key = f"{number}{mode}"
            slots.append(
                {
                    "key": key,
                    "number": number,
                    "mode": mode,
                    "hue": hue,
                    "is_active": key == normalized,
                    "is_compatible": key in compatible,
                }
            )
    return {
        "active_key": normalized,
        "compatible_keys": sorted(compatible),
        "slots": slots,
        "hint": "Highlighted segments mix with your anchor key. Click a segment to filter by key.",
    }
