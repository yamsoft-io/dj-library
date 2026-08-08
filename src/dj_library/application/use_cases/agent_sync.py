from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.domain.entities import LibrarySource, Track, TrackAnalysis
from dj_library.domain.enums import SourceKind
from dj_library.domain.exceptions import ValidationError


def device_track_uri(device_id: str, content_hash: str) -> str:
    fingerprint = content_hash.removeprefix("sha256:")
    return f"device:{device_id}:{fingerprint[:16]}"


@dataclass(slots=True)
class DesktopAnalysisPayload:
    pipeline: str = "desktop-librosa"
    pipeline_version: str = "1.0"
    bpm: float | None = None
    bpm_confidence: float | None = None
    musical_key: str | None = None
    key_confidence: float | None = None
    loudness_db: float | None = None
    energy: float | None = None
    duration_seconds: float | None = None


@dataclass(slots=True)
class DesktopSyncTrackPayload:
    content_hash: str
    local_path: str
    title: str | None = None
    artist: str | None = None
    album: str | None = None
    genre: str | None = None
    duration_seconds: float | None = None
    analysis: DesktopAnalysisPayload | None = None
    external_metadata: dict | None = None


@dataclass(slots=True)
class DesktopSyncResult:
    inserted: int = 0
    updated: int = 0
    linked: int = 0
    skipped: int = 0
    failed: int = 0
    errors: list[str] = field(default_factory=list)


class SyncDesktopTracks:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        *,
        device_id: str,
        device_name: str | None,
        source_name: str | None,
        tracks: list[DesktopSyncTrackPayload],
    ) -> DesktopSyncResult:
        if not device_id.strip():
            raise ValidationError("device_id is required")
        if not tracks:
            raise ValidationError("At least one track is required")
        if len(tracks) > 500:
            raise ValidationError("A single sync request may include at most 500 tracks")

        result = DesktopSyncResult()
        now = datetime.now(timezone.utc).isoformat()

        with self._uow_factory() as uow:
            source = self._get_or_create_source(
                uow,
                device_id=device_id.strip(),
                device_name=device_name,
                source_name=source_name,
            )
            if source.id is None:
                raise ValidationError("Desktop source could not be persisted")

            for item in tracks:
                try:
                    action = self._sync_track(
                        uow=uow,
                        source_id=source.id,
                        device_id=device_id.strip(),
                        device_name=device_name,
                        item=item,
                        synced_at=now,
                    )
                    setattr(result, action, getattr(result, action) + 1)
                except Exception as exc:
                    result.failed += 1
                    label = item.local_path or item.content_hash
                    result.errors.append(f"{label}: {exc}")

            uow.commit()
        return result

    def _get_or_create_source(
        self,
        uow,
        *,
        device_id: str,
        device_name: str | None,
        source_name: str | None,
    ) -> LibrarySource:
        for existing in uow.sources.list(uow.workspace_id):
            if (
                existing.kind == SourceKind.DESKTOP_AGENT
                and existing.config.get("device_id") == device_id
            ):
                if device_name and existing.config.get("device_name") != device_name:
                    existing.config = {
                        **existing.config,
                        "device_name": device_name,
                        "source_name": source_name or existing.config.get("source_name"),
                    }
                    uow.sources.save(existing)
                return existing

        label = device_name or f"Desktop {device_id[:8]}"
        source = LibrarySource(
            name=label,
            kind=SourceKind.DESKTOP_AGENT,
            location=source_name or "local",
            config={
                "device_id": device_id,
                "device_name": device_name or label,
                "source_name": source_name,
            },
            workspace_id=uow.workspace_id,
        )
        uow.sources.add(source)
        return source

    def _sync_track(
        self,
        *,
        uow,
        source_id: int,
        device_id: str,
        device_name: str | None,
        item: DesktopSyncTrackPayload,
        synced_at: str,
    ) -> str:
        if not item.content_hash.strip():
            raise ValidationError("content_hash is required")
        if not item.local_path.strip():
            raise ValidationError("local_path is required")

        content_hash = item.content_hash.strip()
        uri = device_track_uri(device_id, content_hash)
        external_metadata = {
            **(item.external_metadata or {}),
            "device_id": device_id,
            "device_name": device_name,
            "local_path": item.local_path.strip(),
            "available_on_device": True,
            "last_synced_at": synced_at,
        }

        existing_by_location = uow.tracks.find_by_location(uri)
        existing_by_hash = (
            uow.tracks.find_by_content_hash(content_hash) if content_hash else None
        )
        track = existing_by_location or existing_by_hash

        analysis = item.analysis
        if track is None:
            track = Track(
                title=item.title or item.local_path.rsplit("/", 1)[-1],
                content_hash=content_hash,
            )
            action = "inserted"
        elif existing_by_location:
            action = "updated"
        else:
            action = "linked"

        track.content_hash = content_hash
        track.apply_metadata(
            title=item.title,
            artist=item.artist,
            album=item.album,
            genre=item.genre,
            duration_seconds=(
                item.duration_seconds
                if item.duration_seconds is not None
                else analysis.duration_seconds if analysis else None
            ),
        )
        track.upsert_location(
            source_id,
            uri,
            available=True,
            external_metadata=external_metadata,
        )

        if analysis:
            track.upsert_analysis(
                TrackAnalysis(
                    pipeline=analysis.pipeline,
                    pipeline_version=analysis.pipeline_version,
                    bpm=analysis.bpm,
                    bpm_confidence=analysis.bpm_confidence,
                    musical_key=analysis.musical_key,
                    key_confidence=analysis.key_confidence,
                    loudness_db=analysis.loudness_db,
                    energy=analysis.energy,
                    duration_seconds=analysis.duration_seconds,
                )
            )

        uow.tracks.save(track)
        return action
