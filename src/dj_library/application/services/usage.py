from __future__ import annotations

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.plans import limits_for_tier, require_under_limit
from dj_library.domain.exceptions import ValidationError


def workspace_limits(uow):
    workspace = uow.workspaces.get(uow.workspace_id)
    tier = workspace.subscription_tier if workspace else "free"
    return limits_for_tier(tier)


def enforce_source_limit(uow) -> None:
    if not getattr(uow, "enforce_plan_limits", False):
        return
    limits = workspace_limits(uow)
    current = len(uow.sources.list(uow.workspace_id))
    require_under_limit(current, limits.max_sources, "Source")


def enforce_playlist_limit(uow) -> None:
    if not getattr(uow, "enforce_plan_limits", False):
        return
    limits = workspace_limits(uow)
    current = len(uow.playlists.list(uow.workspace_id))
    require_under_limit(current, limits.max_playlists, "Set")


def enforce_export_allowed(uow) -> None:
    if not getattr(uow, "enforce_plan_limits", False):
        return
    limits = workspace_limits(uow)
    if not limits.export_enabled:
        raise ValidationError("Export requires a Pro subscription.")


def enforce_harmonic_discovery(uow) -> None:
    if not getattr(uow, "enforce_plan_limits", False):
        return
    limits = workspace_limits(uow)
    if not limits.harmonic_discovery:
        raise ValidationError("Harmonic discovery requires a Pro subscription.")


def enforce_track_limit(uow, additional: int = 1) -> None:
    from dj_library.application.models import TrackQuery

    limits = workspace_limits(uow)
    _, total = uow.tracks.list(TrackQuery(limit=1, offset=0))
    if total + additional > limits.max_tracks:
        raise ValidationError(
            f"Track limit reached ({limits.max_tracks}). Upgrade to Pro for more capacity."
        )
