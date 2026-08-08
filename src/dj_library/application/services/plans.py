from __future__ import annotations

from dataclasses import dataclass

from dj_library.domain.exceptions import ValidationError


@dataclass(frozen=True, slots=True)
class PlanLimits:
    max_sources: int
    max_tracks: int
    max_playlists: int
    export_enabled: bool
    harmonic_discovery: bool


PLAN_LIMITS: dict[str, PlanLimits] = {
    "free": PlanLimits(
        max_sources=1,
        max_tracks=500,
        max_playlists=3,
        export_enabled=False,
        harmonic_discovery=False,
    ),
    "pro": PlanLimits(
        max_sources=100,
        max_tracks=100_000,
        max_playlists=1_000,
        export_enabled=True,
        harmonic_discovery=True,
    ),
}


def limits_for_tier(tier: str) -> PlanLimits:
    return PLAN_LIMITS.get(tier, PLAN_LIMITS["free"])


def require_under_limit(current: int, limit: int, resource: str) -> None:
    if current >= limit:
        raise ValidationError(
            f"{resource} limit reached ({limit}). Upgrade to Pro for more capacity."
        )
