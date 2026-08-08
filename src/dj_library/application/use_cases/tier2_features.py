from __future__ import annotations

from datetime import datetime

from dj_library.application.models import TrackQuery
from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.domain.entities import Playlist, PlaylistTrackEntry, utc_now
from dj_library.domain.exceptions import NotFoundError, ValidationError


class RecordSetPerformance:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        user_id: int,
        playlist_id: int,
        tracks: list[dict],
        *,
        event_name: str | None = None,
        event_id: int | None = None,
        performed_at: datetime | None = None,
        notes: str | None = None,
    ) -> dict:
        if not tracks:
            raise ValidationError("At least one track rating is required")
        with self._uow_factory() as uow:
            playlist = uow.playlists.get(playlist_id, uow.workspace_id)
            if not playlist:
                raise NotFoundError(f"Playlist {playlist_id} was not found")
            for item in tracks:
                if item.get("crowd_response", "neutral") not in ("fire", "neutral", "skip"):
                    raise ValidationError("Invalid crowd_response")
            perf_id = uow.tier2.record_performance(
                playlist_id=playlist_id,
                user_id=user_id,
                event_id=event_id,
                event_name=event_name,
                performed_at=performed_at or utc_now(),
                notes=notes,
                created_at=utc_now(),
                tracks=tracks,
            )
            uow.commit()
            return {"id": perf_id, "playlist_id": playlist_id}


class GetCrowdAnalytics:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        with self._uow_factory() as uow:
            data = uow.tier2.crowd_analytics()
            top_fire_tracks = []
            for track_id, count in data.get("top_fire_tracks", []):
                track = uow.tracks.get(track_id)
                if track:
                    top_fire_tracks.append(
                        {
                            "track_id": track_id,
                            "title": track.title,
                            "artist": track.artist,
                            "fire_count": count,
                        }
                    )
            data["top_fire_tracks"] = top_fire_tracks
            return data


class ListSetTemplates:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> list[dict]:
        with self._uow_factory() as uow:
            return uow.tier2.list_templates()


class CreateSetTemplate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, **fields) -> dict:
        with self._uow_factory() as uow:
            result = uow.tier2.create_template(**fields, created_at=utc_now())
            uow.commit()
            return result


class ListEvents:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> list[dict]:
        with self._uow_factory() as uow:
            return uow.tier2.list_events()


class CreateEvent:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, user_id: int, **fields) -> dict:
        with self._uow_factory() as uow:
            result = uow.tier2.create_event(**fields, created_by=user_id, created_at=utc_now())
            uow.commit()
            return result


class CreateSetFromTemplate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, template_id: int) -> dict:
        with self._uow_factory() as uow:
            template = uow.tier2.get_template(template_id)
            if not template:
                raise NotFoundError("Template not found")
            playlist = Playlist(
                name=template["name"],
                description=template.get("description"),
                workspace_id=uow.workspace_id,
            )
            uow.playlists.add(playlist)
            uow.commit()
            return {
                "playlist_id": playlist.id,
                "template_id": template_id,
                "suggested_track_count": template.get("target_track_count"),
            }


class SuggestTracksForTemplate:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, template_id: int, limit: int = 30) -> dict:
        with self._uow_factory() as uow:
            template = uow.tier2.get_template(template_id)
            if not template:
                raise NotFoundError("Template not found")
            tracks, total = uow.tracks.list(TrackQuery(limit=limit))
            avg_duration = 240.0
            durations = [t.duration_seconds for t in tracks if t.duration_seconds]
            if durations:
                avg_duration = sum(durations) / len(durations)
            needed = template.get("target_track_count")
            if needed is None and template.get("duration_minutes"):
                needed = max(1, int((template["duration_minutes"] * 60) / avg_duration))
            return {
                "template_id": template_id,
                "estimated_track_count": needed,
                "library_track_count": total,
                "suggested_tracks": [
                    {"id": t.id, "title": t.title, "artist": t.artist}
                    for t in tracks[:limit]
                ],
            }
