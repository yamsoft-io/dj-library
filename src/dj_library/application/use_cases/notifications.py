from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.domain.entities import Notification, utc_now
from dj_library.domain.exceptions import ValidationError


class ListNotifications:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, limit: int = 50, unread_only: bool = False) -> list[Notification]:
        with self._uow_factory() as uow:
            return uow.notifications.list(
                uow.workspace_id,
                limit=limit,
                unread_only=unread_only,
            )


class MarkNotificationRead:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, notification_id: int) -> None:
        with self._uow_factory() as uow:
            notification = uow.notifications.get(notification_id, uow.workspace_id)
            if not notification:
                from dj_library.domain.exceptions import NotFoundError

                raise NotFoundError(f"Notification {notification_id} not found")
            notification.read = True
            uow.notifications.save(notification)
            uow.commit()


def create_notification(
    uow,
    *,
    kind: str,
    title: str,
    body: str | None = None,
    user_id: int | None = None,
) -> Notification:
    notification = Notification(
        workspace_id=uow.workspace_id,
        user_id=user_id,
        kind=kind,
        title=title,
        body=body,
    )
    return uow.notifications.add(notification)


class SyncSpotifySources:
    """Queue import jobs for Spotify sources with auto_sync enabled."""

    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        from dj_library.domain.entities import ImportJob
        from dj_library.domain.enums import SourceKind

        queued = 0
        notifications: list[str] = []
        with self._uow_factory() as uow:
            sources = uow.sources.list(uow.workspace_id)
            for source in sources:
                if source.kind not in (SourceKind.SPOTIFY_PLAYLIST, SourceKind.SPOTIFY_LIKED):
                    continue
                config = source.config or {}
                if not config.get("auto_sync"):
                    continue
                job = ImportJob(
                    source_id=source.id or 0,
                    workspace_id=uow.workspace_id,
                    analyze=True,
                )
                uow.jobs.add(job)
                queued += 1
                create_notification(
                    uow,
                    kind="spotify_sync",
                    title=f"Sync queued for {source.name}",
                    body="New tracks will be imported and analyzed.",
                )
                notifications.append(source.name)
            uow.commit()
        return {"queued": queued, "sources": notifications}


class RunSpotifySyncAllWorkspaces:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        total = 0
        with self._uow_factory() as uow:
            workspace_ids = uow.workspaces.list_ids()
        for workspace_id in workspace_ids:
            result = SyncSpotifySources(
                self._uow_factory.with_workspace(workspace_id)
            ).execute()
            total += result["queued"]
        return {"queued_jobs": total}

