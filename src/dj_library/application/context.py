from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class WorkspaceContext:
    workspace_id: int = 1
    user_id: int | None = None
    role: str | None = None
