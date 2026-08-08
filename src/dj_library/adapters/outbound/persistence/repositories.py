from __future__ import annotations

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session, aliased, selectinload

from dj_library.application.models import TrackQuery
from dj_library.domain.entities import (
    ImportJob,
    LibrarySource,
    Notification,
    Playlist,
    PlaylistTrackEntry,
    Crate,
    CrateTrackEntry,
    Track,
    TrackAnalysis,
    TrackLocation,
    User,
    UserMetadata,
    Workspace,
    WorkspaceInvite,
    WorkspaceMember,
)
from dj_library.domain.enums import ImportJobStatus, SourceKind

from .models import (
    AudioAnalysisRecord,
    ImportJobRecord,
    LibrarySourceRecord,
    NotificationRecord,
    PlaylistRecord,
    PlaylistTrackRecord,
    TrackLocationRecord,
    TrackRecord,
    UserMetadataRecord,
    UserRecord,
    WorkspaceInviteRecord,
    WorkspaceMemberRecord,
    WorkspaceRecord,
    EventRecord,
    SetPerformanceRecord,
    SetPerformanceTrackRecord,
    SetTemplateRecord,
    CrateRecord,
    CrateTrackRecord,
    PlaylistCrateRecord,
)


def _track_options():
    return (
        selectinload(TrackRecord.locations),
        selectinload(TrackRecord.analyses),
        selectinload(TrackRecord.user_metadata_rows),
    )


def _to_track(record: TrackRecord, workspace_id: int = 1, user_id: int | None = None) -> Track:
    metadata = None
    for row in record.user_metadata_rows:
        if row.workspace_id == workspace_id and (
            user_id is None or row.user_id == user_id
        ):
            metadata = UserMetadata(
                rating=row.rating,
                energy_override=row.energy_override,
                bpm_override=row.bpm_override,
                key_override=row.key_override,
                tags=set(row.tags or []),
                notes=row.notes,
            )
            break
    return Track(
        id=record.id,
        content_hash=record.content_hash,
        title=record.title,
        artist=record.artist,
        album=record.album,
        genre=record.genre,
        duration_seconds=record.duration_seconds,
        imported_at=record.imported_at,
        updated_at=record.updated_at,
        locations=[
            TrackLocation(
                id=item.id,
                source_id=item.source_id,
                uri=item.uri,
                available=item.available,
                external_metadata=dict(item.external_metadata or {}),
                first_seen_at=item.first_seen_at,
                last_seen_at=item.last_seen_at,
            )
            for item in record.locations
        ],
        analyses=[
            TrackAnalysis(
                id=item.id,
                pipeline=item.pipeline,
                pipeline_version=item.pipeline_version,
                bpm=item.bpm,
                bpm_confidence=item.bpm_confidence,
                musical_key=item.musical_key,
                key_confidence=item.key_confidence,
                loudness_db=item.loudness_db,
                energy=item.energy,
                duration_seconds=item.duration_seconds,
                analyzed_at=item.analyzed_at,
            )
            for item in record.analyses
        ],
        user_metadata=metadata,
    )


class SqlAlchemyTrackRepository:
    def __init__(self, session: Session, workspace_id: int = 1, user_id: int | None = None):
        self._session = session
        self._workspace_id = workspace_id
        self._user_id = user_id

    def _workspace_source_ids(self):
        return select(LibrarySourceRecord.id).where(
            LibrarySourceRecord.workspace_id == self._workspace_id
        )

    def _track_visible_in_workspace(self, track_id: int) -> bool:
        count = self._session.scalar(
            select(func.count())
            .select_from(TrackLocationRecord)
            .where(
                TrackLocationRecord.track_id == track_id,
                TrackLocationRecord.source_id.in_(self._workspace_source_ids()),
            )
        )
        return bool(count)

    def get(self, track_id: int) -> Track | None:
        if not self._track_visible_in_workspace(track_id):
            return None
        record = self._session.scalar(
            select(TrackRecord).where(TrackRecord.id == track_id).options(*_track_options())
        )
        return _to_track(record, self._workspace_id, self._user_id) if record else None

    def find_by_location(self, uri: str) -> Track | None:
        record = self._session.scalar(
            select(TrackRecord)
            .join(TrackLocationRecord)
            .where(TrackLocationRecord.uri == uri)
            .options(*_track_options())
        )
        return _to_track(record, self._workspace_id, self._user_id) if record else None

    def find_by_content_hash(self, content_hash: str) -> Track | None:
        record = self._session.scalar(
            select(TrackRecord)
            .where(TrackRecord.content_hash == content_hash)
            .options(*_track_options())
            .limit(1)
        )
        return _to_track(record, self._workspace_id, self._user_id) if record else None

    def save(self, track: Track) -> Track:
        record = self._session.get(TrackRecord, track.id) if track.id else None
        if record is None:
            record = TrackRecord(
                content_hash=track.content_hash,
                title=track.title,
                artist=track.artist,
                album=track.album,
                genre=track.genre,
                duration_seconds=track.duration_seconds,
                imported_at=track.imported_at,
                updated_at=track.updated_at,
            )
            self._session.add(record)
            self._session.flush()
            track.id = record.id
        else:
            record.content_hash = track.content_hash
            record.title = track.title
            record.artist = track.artist
            record.album = track.album
            record.genre = track.genre
            record.duration_seconds = track.duration_seconds
            record.updated_at = track.updated_at

        for location in track.locations:
            location_record = (
                self._session.get(TrackLocationRecord, location.id) if location.id else None
            )
            if location_record is None:
                location_record = self._session.scalar(
                    select(TrackLocationRecord).where(
                        TrackLocationRecord.source_id == location.source_id,
                        TrackLocationRecord.uri == location.uri,
                    )
                )
            if location_record is None:
                location_record = TrackLocationRecord(
                    track_id=record.id,
                    source_id=location.source_id,
                    uri=location.uri,
                    available=location.available,
                    external_metadata=dict(location.external_metadata or {}),
                    first_seen_at=location.first_seen_at,
                    last_seen_at=location.last_seen_at,
                )
                self._session.add(location_record)
                self._session.flush()
                location.id = location_record.id
            else:
                location_record.track_id = record.id
                location_record.source_id = location.source_id
                location_record.available = location.available
                location_record.last_seen_at = location.last_seen_at
                location_record.external_metadata = dict(location.external_metadata or {})

        for analysis in track.analyses:
            analysis_record = (
                self._session.get(AudioAnalysisRecord, analysis.id) if analysis.id else None
            )
            if analysis_record is None:
                analysis_record = self._session.scalar(
                    select(AudioAnalysisRecord).where(
                        AudioAnalysisRecord.track_id == record.id,
                        AudioAnalysisRecord.pipeline == analysis.pipeline,
                        AudioAnalysisRecord.pipeline_version == analysis.pipeline_version,
                    )
                )
            if analysis_record is None:
                analysis_record = AudioAnalysisRecord(
                    track_id=record.id,
                    pipeline=analysis.pipeline,
                    pipeline_version=analysis.pipeline_version,
                    bpm=analysis.bpm,
                    bpm_confidence=analysis.bpm_confidence,
                    musical_key=analysis.musical_key,
                    key_confidence=analysis.key_confidence,
                    loudness_db=analysis.loudness_db,
                    energy=analysis.energy,
                    duration_seconds=analysis.duration_seconds,
                    analyzed_at=analysis.analyzed_at,
                )
                self._session.add(analysis_record)
                self._session.flush()
                analysis.id = analysis_record.id
            else:
                analysis_record.bpm = analysis.bpm
                analysis_record.bpm_confidence = analysis.bpm_confidence
                analysis_record.musical_key = analysis.musical_key
                analysis_record.key_confidence = analysis.key_confidence
                analysis_record.loudness_db = analysis.loudness_db
                analysis_record.energy = analysis.energy
                analysis_record.duration_seconds = analysis.duration_seconds
                analysis_record.analyzed_at = analysis.analyzed_at

        if track.user_metadata is not None and self._user_id is not None:
            metadata_record = self._session.get(
                UserMetadataRecord,
                {
                    "workspace_id": self._workspace_id,
                    "user_id": self._user_id,
                    "track_id": record.id,
                },
            )
            if metadata_record is None:
                metadata_record = UserMetadataRecord(
                    workspace_id=self._workspace_id,
                    user_id=self._user_id,
                    track_id=record.id,
                    tags=[],
                )
                self._session.add(metadata_record)
            metadata_record.rating = track.user_metadata.rating
            metadata_record.energy_override = track.user_metadata.energy_override
            metadata_record.bpm_override = track.user_metadata.bpm_override
            metadata_record.key_override = track.user_metadata.key_override
            metadata_record.tags = sorted(track.user_metadata.tags)
            metadata_record.notes = track.user_metadata.notes

        self._session.flush()
        return track

    def list(self, query: TrackQuery) -> tuple[list[Track], int]:
        workspace_location = (
            select(TrackLocationRecord.track_id)
            .where(TrackLocationRecord.source_id.in_(self._workspace_source_ids()))
            .distinct()
            .subquery()
        )
        filters = [TrackRecord.id.in_(select(workspace_location.c.track_id))]
        if query.search:
            pattern = f"%{query.search}%"
            filters.append(
                or_(
                    TrackRecord.title.ilike(pattern),
                    TrackRecord.artist.ilike(pattern),
                    TrackRecord.album.ilike(pattern),
                    TrackRecord.genre.ilike(pattern),
                )
            )
        if query.source_id is not None:
            filters.append(TrackLocationRecord.source_id == query.source_id)
        if query.available is not None:
            filters.append(TrackLocationRecord.available == query.available)

        needs_location_join = (
            query.source_id is not None
            or query.available is not None
        )
        needs_analysis_join = (
            query.bpm_min is not None
            or query.bpm_max is not None
            or query.key is not None
            or query.has_analysis is not None
            or query.sort_by in ("bpm", "energy")
        )

        metadata_alias = aliased(UserMetadataRecord)
        metadata_join = (
            (metadata_alias.track_id == TrackRecord.id)
            & (metadata_alias.workspace_id == self._workspace_id)
        )
        if self._user_id is not None:
            metadata_join = metadata_join & (metadata_alias.user_id == self._user_id)
        analysis_alias = aliased(AudioAnalysisRecord)

        if query.bpm_min is not None or query.bpm_max is not None:
            bpm_expr = func.coalesce(metadata_alias.bpm_override, analysis_alias.bpm)
            if query.bpm_min is not None:
                filters.append(bpm_expr >= query.bpm_min)
            if query.bpm_max is not None:
                filters.append(bpm_expr <= query.bpm_max)

        if query.key:
            key_pattern = f"%{query.key}%"
            filters.append(
                or_(
                    metadata_alias.key_override.ilike(key_pattern),
                    analysis_alias.musical_key.ilike(key_pattern),
                )
            )

        if query.has_analysis is True:
            filters.append(
                or_(
                    metadata_alias.bpm_override.is_not(None),
                    metadata_alias.key_override.is_not(None),
                    analysis_alias.bpm.is_not(None),
                    analysis_alias.musical_key.is_not(None),
                )
            )
        elif query.has_analysis is False:
            filters.append(
                and_(
                    metadata_alias.bpm_override.is_(None),
                    metadata_alias.key_override.is_(None),
                    or_(
                        analysis_alias.id.is_(None),
                        and_(
                            analysis_alias.bpm.is_(None),
                            analysis_alias.musical_key.is_(None),
                        ),
                    ),
                )
            )

        count_stmt = select(func.count(func.distinct(TrackRecord.id))).select_from(TrackRecord)
        data_stmt = select(TrackRecord).options(*_track_options())

        if needs_location_join:
            count_stmt = count_stmt.join(TrackLocationRecord)
            data_stmt = data_stmt.join(TrackLocationRecord)
        if needs_analysis_join:
            count_stmt = count_stmt.outerjoin(
                metadata_alias,
                metadata_join,
            ).outerjoin(analysis_alias, analysis_alias.track_id == TrackRecord.id)
            data_stmt = data_stmt.outerjoin(
                metadata_alias,
                metadata_join,
            ).outerjoin(analysis_alias, analysis_alias.track_id == TrackRecord.id)

        if filters:
            count_stmt = count_stmt.where(*filters)
            data_stmt = data_stmt.where(*filters)

        sort_column = TrackRecord.title
        if query.sort_by == "bpm":
            sort_column = func.coalesce(metadata_alias.bpm_override, analysis_alias.bpm)
        elif query.sort_by == "artist":
            sort_column = TrackRecord.artist
        elif query.sort_by == "imported_at":
            sort_column = TrackRecord.imported_at
        elif query.sort_by == "energy":
            sort_column = analysis_alias.energy

        order = sort_column.desc() if query.sort_dir == "desc" else sort_column.asc()
        total = self._session.scalar(count_stmt) or 0
        records = self._session.scalars(
            data_stmt.distinct().order_by(order).offset(query.offset).limit(query.limit)
        ).all()
        return [_to_track(record, self._workspace_id, self._user_id) for record in records], int(total)

    def mark_source_locations_unavailable_before(self, source_id: int, seen_after) -> int:
        result = self._session.execute(
            update(TrackLocationRecord)
            .where(
                TrackLocationRecord.source_id == source_id,
                TrackLocationRecord.last_seen_at < seen_after,
                TrackLocationRecord.available.is_(True),
            )
            .values(available=False)
        )
        return int(result.rowcount or 0)


class SqlAlchemySourceRepository:
    def __init__(self, session: Session, workspace_id: int = 1):
        self._session = session
        self._workspace_id = workspace_id

    @staticmethod
    def _to_domain(record: LibrarySourceRecord) -> LibrarySource:
        return LibrarySource(
            id=record.id,
            name=record.name,
            kind=SourceKind(record.kind),
            location=record.location,
            config=record.config or {},
            enabled=record.enabled,
            workspace_id=record.workspace_id,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    def get(self, source_id: int) -> LibrarySource | None:
        record = self._session.get(LibrarySourceRecord, source_id)
        return self._to_domain(record) if record else None

    def add(self, source: LibrarySource) -> LibrarySource:
        record = LibrarySourceRecord(
            workspace_id=source.workspace_id,
            name=source.name,
            kind=source.kind.value,
            location=source.location,
            config=source.config,
            enabled=source.enabled,
            created_at=source.created_at,
            updated_at=source.updated_at,
        )
        self._session.add(record)
        self._session.flush()
        source.id = record.id
        return source

    def save(self, source: LibrarySource) -> LibrarySource:
        if source.id is None:
            return self.add(source)
        record = self._session.get(LibrarySourceRecord, source.id)
        if record is None:
            return self.add(source)
        record.name = source.name
        record.kind = source.kind.value
        record.location = source.location
        record.config = source.config
        record.enabled = source.enabled
        record.updated_at = source.updated_at
        self._session.flush()
        return source

    def list(self, workspace_id: int | None = None) -> list[LibrarySource]:
        wid = workspace_id if workspace_id is not None else self._workspace_id
        records = self._session.scalars(
            select(LibrarySourceRecord)
            .where(LibrarySourceRecord.workspace_id == wid)
            .order_by(LibrarySourceRecord.name)
        ).all()
        return [self._to_domain(record) for record in records]


class SqlAlchemyImportJobRepository:
    def __init__(self, session: Session, workspace_id: int = 1):
        self._session = session
        self._workspace_id = workspace_id

    @staticmethod
    def _to_domain(record: ImportJobRecord) -> ImportJob:
        return ImportJob(
            id=record.id,
            workspace_id=record.workspace_id,
            source_id=record.source_id,
            analyze=record.analyze,
            dry_run=record.dry_run,
            batch_size=record.batch_size,
            status=ImportJobStatus(record.status),
            discovered=record.discovered,
            inserted=record.inserted,
            updated=record.updated,
            linked=record.linked,
            skipped=record.skipped,
            failed=record.failed,
            analysis_failed=record.analysis_failed,
            errors=list(record.errors or []),
            created_at=record.created_at,
            started_at=record.started_at,
            completed_at=record.completed_at,
        )

    def get(self, job_id: int) -> ImportJob | None:
        record = self._session.scalar(
            select(ImportJobRecord).where(
                ImportJobRecord.id == job_id,
                ImportJobRecord.workspace_id == self._workspace_id,
            )
        )
        return self._to_domain(record) if record else None

    def add(self, job: ImportJob) -> ImportJob:
        record = ImportJobRecord(
            workspace_id=job.workspace_id,
            source_id=job.source_id,
            analyze=job.analyze,
            dry_run=job.dry_run,
            batch_size=job.batch_size,
            status=job.status.value,
            discovered=job.discovered,
            inserted=job.inserted,
            updated=job.updated,
            linked=job.linked,
            skipped=job.skipped,
            failed=job.failed,
            analysis_failed=job.analysis_failed,
            errors=job.errors,
            created_at=job.created_at,
            started_at=job.started_at,
            completed_at=job.completed_at,
        )
        self._session.add(record)
        self._session.flush()
        job.id = record.id
        return job

    def save(self, job: ImportJob) -> ImportJob:
        if job.id is None:
            return self.add(job)
        record = self._session.get(ImportJobRecord, job.id)
        if record is None:
            return self.add(job)
        record.status = job.status.value
        record.discovered = job.discovered
        record.inserted = job.inserted
        record.updated = job.updated
        record.linked = job.linked
        record.skipped = job.skipped
        record.failed = job.failed
        record.analysis_failed = job.analysis_failed
        record.errors = list(job.errors)
        record.started_at = job.started_at
        record.completed_at = job.completed_at
        self._session.flush()
        return job

    def list(self, limit: int = 100, offset: int = 0) -> list[ImportJob]:
        records = self._session.scalars(
            select(ImportJobRecord)
            .where(ImportJobRecord.workspace_id == self._workspace_id)
            .order_by(ImportJobRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return [self._to_domain(record) for record in records]

    def claim_next_queued(self) -> ImportJob | None:
        record = self._session.scalar(
            select(ImportJobRecord)
            .where(ImportJobRecord.status == ImportJobStatus.QUEUED.value)
            .order_by(ImportJobRecord.created_at)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        return self._to_domain(record) if record else None


def _to_playlist(record: PlaylistRecord) -> Playlist:
    crate_ids = [link.crate_id for link in record.crate_links]
    primary_crate_id = record.crate_id or (crate_ids[0] if crate_ids else None)
    return Playlist(
        id=record.id,
        workspace_id=record.workspace_id,
        name=record.name,
        description=record.description,
        share_token=record.share_token,
        is_public=record.is_public,
        parent_playlist_id=record.parent_playlist_id,
        version_label=record.version_label,
        version_number=record.version_number or 1,
        crate_id=primary_crate_id,
        crate_ids=crate_ids or ([primary_crate_id] if primary_crate_id else []),
        created_at=record.created_at,
        updated_at=record.updated_at,
        tracks=[
            PlaylistTrackEntry(
                id=item.id,
                track_id=item.track_id,
                position=item.position,
                notes=item.notes,
            )
            for item in record.tracks
        ],
    )


class SqlAlchemyPlaylistRepository:
    def __init__(self, session: Session, workspace_id: int = 1):
        self._session = session
        self._workspace_id = workspace_id

    def _sync_crate_links(self, playlist_id: int, crate_ids: list[int]) -> None:
        record = self._session.scalar(
            select(PlaylistRecord)
            .where(PlaylistRecord.id == playlist_id)
            .options(selectinload(PlaylistRecord.crate_links))
        )
        if not record:
            return
        record.crate_links.clear()
        self._session.flush()
        seen: set[int] = set()
        for crate_id in crate_ids:
            if crate_id in seen:
                continue
            seen.add(crate_id)
            record.crate_links.append(PlaylistCrateRecord(playlist_id=playlist_id, crate_id=crate_id))
        record.crate_id = crate_ids[0] if crate_ids else None
        self._session.flush()

    def get(self, playlist_id: int, workspace_id: int | None = None) -> Playlist | None:
        wid = workspace_id if workspace_id is not None else self._workspace_id
        record = self._session.scalar(
            select(PlaylistRecord)
            .where(PlaylistRecord.id == playlist_id, PlaylistRecord.workspace_id == wid)
            .options(
                selectinload(PlaylistRecord.tracks),
                selectinload(PlaylistRecord.crate_links),
            )
        )
        return _to_playlist(record) if record else None

    def get_by_share_token(self, share_token: str) -> Playlist | None:
        record = self._session.scalar(
            select(PlaylistRecord)
            .where(
                PlaylistRecord.share_token == share_token,
                PlaylistRecord.is_public.is_(True),
            )
            .options(
                selectinload(PlaylistRecord.tracks),
                selectinload(PlaylistRecord.crate_links),
            )
        )
        return _to_playlist(record) if record else None

    def add(self, playlist: Playlist) -> Playlist:
        crate_ids = playlist.crate_ids or ([playlist.crate_id] if playlist.crate_id else [])
        record = PlaylistRecord(
            workspace_id=playlist.workspace_id,
            name=playlist.name,
            description=playlist.description,
            share_token=playlist.share_token,
            is_public=playlist.is_public,
            parent_playlist_id=playlist.parent_playlist_id,
            version_label=playlist.version_label,
            version_number=playlist.version_number,
            crate_id=crate_ids[0] if crate_ids else playlist.crate_id,
            created_at=playlist.created_at,
            updated_at=playlist.updated_at,
        )
        self._session.add(record)
        self._session.flush()
        playlist.id = record.id
        for entry in playlist.tracks:
            row = PlaylistTrackRecord(
                playlist_id=record.id,
                track_id=entry.track_id,
                position=entry.position,
                notes=entry.notes,
            )
            self._session.add(row)
        self._session.flush()
        if crate_ids:
            self._sync_crate_links(record.id, crate_ids)
        playlist.crate_ids = crate_ids
        playlist.crate_id = crate_ids[0] if crate_ids else None
        return playlist

    def save(self, playlist: Playlist) -> Playlist:
        if playlist.id is None:
            return self.add(playlist)
        record = self._session.scalar(
            select(PlaylistRecord)
            .where(PlaylistRecord.id == playlist.id)
            .options(selectinload(PlaylistRecord.tracks))
        )
        if record is None:
            return self.add(playlist)
        record.name = playlist.name
        record.description = playlist.description
        record.share_token = playlist.share_token
        record.is_public = playlist.is_public
        record.parent_playlist_id = playlist.parent_playlist_id
        record.version_label = playlist.version_label
        record.version_number = playlist.version_number
        record.crate_id = playlist.crate_id
        record.updated_at = playlist.updated_at
        crate_ids = playlist.crate_ids or ([playlist.crate_id] if playlist.crate_id else [])
        self._sync_crate_links(record.id, crate_ids)
        playlist.crate_ids = crate_ids
        playlist.crate_id = crate_ids[0] if crate_ids else None

        for row in list(record.tracks):
            self._session.delete(row)
        self._session.flush()
        for entry in sorted(playlist.tracks, key=lambda e: e.position):
            row = PlaylistTrackRecord(
                playlist_id=record.id,
                track_id=entry.track_id,
                position=entry.position,
                notes=entry.notes,
            )
            self._session.add(row)
        self._session.flush()
        return playlist

    def delete(self, playlist_id: int, workspace_id: int | None = None) -> bool:
        wid = workspace_id if workspace_id is not None else self._workspace_id
        record = self._session.scalar(
            select(PlaylistRecord).where(
                PlaylistRecord.id == playlist_id,
                PlaylistRecord.workspace_id == wid,
            )
        )
        if record is None:
            return False
        self._session.delete(record)
        return True

    def list(self, workspace_id: int | None = None) -> list[Playlist]:
        wid = workspace_id if workspace_id is not None else self._workspace_id
        records = self._session.scalars(
            select(PlaylistRecord)
            .where(PlaylistRecord.workspace_id == wid)
            .options(
                selectinload(PlaylistRecord.tracks),
                selectinload(PlaylistRecord.crate_links),
            )
            .order_by(PlaylistRecord.updated_at.desc())
        ).all()
        return [_to_playlist(record) for record in records]


class SqlAlchemyWorkspaceRepository:
    def __init__(self, session: Session):
        self._session = session

    def get(self, workspace_id: int) -> Workspace | None:
        record = self._session.get(WorkspaceRecord, workspace_id)
        if record is None:
            return None
        return Workspace(
            id=record.id,
            name=record.name,
            subscription_tier=record.subscription_tier,
            stripe_customer_id=record.stripe_customer_id,
            stripe_subscription_id=record.stripe_subscription_id,
            created_at=record.created_at,
        )

    def get_default(self) -> Workspace | None:
        record = self._session.scalar(select(WorkspaceRecord).order_by(WorkspaceRecord.id).limit(1))
        if record is None:
            return None
        return Workspace(
            id=record.id,
            name=record.name,
            subscription_tier=getattr(record, "subscription_tier", "free"),
            stripe_customer_id=getattr(record, "stripe_customer_id", None),
            stripe_subscription_id=getattr(record, "stripe_subscription_id", None),
            created_at=record.created_at,
        )

    def add(self, workspace: Workspace) -> Workspace:
        record = WorkspaceRecord(
            name=workspace.name,
            subscription_tier=workspace.subscription_tier,
            created_at=workspace.created_at,
        )
        self._session.add(record)
        self._session.flush()
        workspace.id = record.id
        return workspace

    def save(self, workspace: Workspace) -> Workspace:
        record = self._session.get(WorkspaceRecord, workspace.id)
        if record is None:
            return self.add(workspace)
        record.name = workspace.name
        record.subscription_tier = workspace.subscription_tier
        record.stripe_customer_id = workspace.stripe_customer_id
        record.stripe_subscription_id = workspace.stripe_subscription_id
        self._session.flush()
        return workspace

    def list_ids(self) -> list[int]:
        return list(self._session.scalars(select(WorkspaceRecord.id)).all())


class SqlAlchemyUserRepository:
    def __init__(self, session: Session):
        self._session = session

    @staticmethod
    def _to_domain(record: UserRecord) -> User:
        return User(
            id=record.id,
            email=record.email,
            password_hash=record.password_hash,
            workspace_id=record.workspace_id,
            created_at=record.created_at,
            email_verified=getattr(record, "email_verified", False),
            verification_token=getattr(record, "verification_token", None),
            reset_token=getattr(record, "reset_token", None),
            reset_token_expires=getattr(record, "reset_token_expires", None),
            oauth_provider=getattr(record, "oauth_provider", None),
            oauth_id=getattr(record, "oauth_id", None),
            public_slug=getattr(record, "public_slug", None),
            display_name=getattr(record, "display_name", None),
            bio=getattr(record, "bio", None),
            genres=list(getattr(record, "genres", None) or []),
            featured_playlist_ids=list(getattr(record, "featured_playlist_ids", None) or []),
        )

    def get_by_email(self, email: str) -> User | None:
        record = self._session.scalar(select(UserRecord).where(UserRecord.email == email.lower()))
        return self._to_domain(record) if record else None

    def get(self, user_id: int) -> User | None:
        record = self._session.get(UserRecord, user_id)
        return self._to_domain(record) if record else None

    def get_by_public_slug(self, slug: str) -> User | None:
        record = self._session.scalar(
            select(UserRecord).where(UserRecord.public_slug == slug.lower())
        )
        return self._to_domain(record) if record else None

    def get_by_verification_token(self, token: str) -> User | None:
        record = self._session.scalar(
            select(UserRecord).where(UserRecord.verification_token == token)
        )
        return self._to_domain(record) if record else None

    def get_by_reset_token(self, token: str) -> User | None:
        record = self._session.scalar(select(UserRecord).where(UserRecord.reset_token == token))
        return self._to_domain(record) if record else None

    def get_by_oauth(self, provider: str, oauth_id: str) -> User | None:
        record = self._session.scalar(
            select(UserRecord).where(
                UserRecord.oauth_provider == provider,
                UserRecord.oauth_id == oauth_id,
            )
        )
        return self._to_domain(record) if record else None

    def add(self, user: User) -> User:
        record = UserRecord(
            email=user.email.lower(),
            password_hash=user.password_hash,
            workspace_id=user.workspace_id,
            created_at=user.created_at,
            email_verified=user.email_verified,
            verification_token=user.verification_token,
            reset_token=user.reset_token,
            reset_token_expires=user.reset_token_expires,
            oauth_provider=user.oauth_provider,
            oauth_id=user.oauth_id,
            public_slug=user.public_slug,
            bio=user.bio,
            genres=user.genres,
            featured_playlist_ids=user.featured_playlist_ids,
        )
        self._session.add(record)
        self._session.flush()
        user.id = record.id
        return user

    def save(self, user: User) -> User:
        if user.id is None:
            return self.add(user)
        record = self._session.get(UserRecord, user.id)
        if record is None:
            return self.add(user)
        record.email = user.email.lower()
        record.password_hash = user.password_hash
        record.workspace_id = user.workspace_id
        record.email_verified = user.email_verified
        record.verification_token = user.verification_token
        record.reset_token = user.reset_token
        record.reset_token_expires = user.reset_token_expires
        record.oauth_provider = user.oauth_provider
        record.oauth_id = user.oauth_id
        record.public_slug = user.public_slug
        record.display_name = user.display_name
        record.bio = user.bio
        record.genres = user.genres
        record.featured_playlist_ids = user.featured_playlist_ids
        self._session.flush()
        return user


class SqlAlchemyNotificationRepository:
    def __init__(self, session: Session, workspace_id: int = 1):
        self._session = session
        self._workspace_id = workspace_id

    @staticmethod
    def _to_domain(record: NotificationRecord) -> Notification:
        return Notification(
            id=record.id,
            workspace_id=record.workspace_id,
            user_id=record.user_id,
            kind=record.kind,
            title=record.title,
            body=record.body,
            read=record.read,
            created_at=record.created_at,
        )

    def get(self, notification_id: int, workspace_id: int) -> Notification | None:
        record = self._session.scalar(
            select(NotificationRecord).where(
                NotificationRecord.id == notification_id,
                NotificationRecord.workspace_id == workspace_id,
            )
        )
        return self._to_domain(record) if record else None

    def add(self, notification: Notification) -> Notification:
        record = NotificationRecord(
            workspace_id=notification.workspace_id,
            user_id=notification.user_id,
            kind=notification.kind,
            title=notification.title,
            body=notification.body,
            read=notification.read,
            created_at=notification.created_at,
        )
        self._session.add(record)
        self._session.flush()
        notification.id = record.id
        return notification

    def save(self, notification: Notification) -> Notification:
        record = self._session.get(NotificationRecord, notification.id)
        if record is None:
            return self.add(notification)
        record.read = notification.read
        self._session.flush()
        return notification

    def list(
        self, workspace_id: int, limit: int = 50, unread_only: bool = False
    ) -> list[Notification]:
        query = select(NotificationRecord).where(NotificationRecord.workspace_id == workspace_id)
        if unread_only:
            query = query.where(NotificationRecord.read.is_(False))
        records = self._session.scalars(
            query.order_by(NotificationRecord.created_at.desc()).limit(limit)
        ).all()
        return [self._to_domain(r) for r in records]


class SqlAlchemyWorkspaceMemberRepository:
    def __init__(self, session: Session):
        self._session = session

    @staticmethod
    def _to_domain(record: WorkspaceMemberRecord) -> WorkspaceMember:
        return WorkspaceMember(
            workspace_id=record.workspace_id,
            user_id=record.user_id,
            role=record.role,
            joined_at=record.joined_at,
        )

    def add(self, member: WorkspaceMember) -> WorkspaceMember:
        record = WorkspaceMemberRecord(
            workspace_id=member.workspace_id,
            user_id=member.user_id,
            role=member.role,
            joined_at=member.joined_at,
        )
        self._session.add(record)
        self._session.flush()
        return member

    def list(self, workspace_id: int) -> list[WorkspaceMember]:
        records = self._session.scalars(
            select(WorkspaceMemberRecord).where(WorkspaceMemberRecord.workspace_id == workspace_id)
        ).all()
        return [self._to_domain(r) for r in records]

    def get(self, workspace_id: int, user_id: int) -> WorkspaceMember | None:
        record = self._session.scalar(
            select(WorkspaceMemberRecord).where(
                WorkspaceMemberRecord.workspace_id == workspace_id,
                WorkspaceMemberRecord.user_id == user_id,
            )
        )
        return self._to_domain(record) if record else None

    def list_for_user(self, user_id: int) -> list[WorkspaceMember]:
        records = self._session.scalars(
            select(WorkspaceMemberRecord).where(WorkspaceMemberRecord.user_id == user_id)
        ).all()
        return [self._to_domain(r) for r in records]

    def delete(self, workspace_id: int, user_id: int) -> bool:
        record = self._session.scalar(
            select(WorkspaceMemberRecord).where(
                WorkspaceMemberRecord.workspace_id == workspace_id,
                WorkspaceMemberRecord.user_id == user_id,
            )
        )
        if record is None:
            return False
        self._session.delete(record)
        self._session.flush()
        return True

    def update_role(self, workspace_id: int, user_id: int, role: str) -> WorkspaceMember:
        record = self._session.scalar(
            select(WorkspaceMemberRecord).where(
                WorkspaceMemberRecord.workspace_id == workspace_id,
                WorkspaceMemberRecord.user_id == user_id,
            )
        )
        if record is None:
            raise ValueError("Member not found")
        record.role = role
        self._session.flush()
        return self._to_domain(record)


class SqlAlchemyWorkspaceInviteRepository:
    def __init__(self, session: Session):
        self._session = session

    @staticmethod
    def _to_domain(record: WorkspaceInviteRecord) -> WorkspaceInvite:
        return WorkspaceInvite(
            id=record.id,
            workspace_id=record.workspace_id,
            email=record.email,
            role=record.role,
            token=record.token,
            expires_at=record.expires_at,
            created_at=record.created_at,
        )

    def add(self, invite: WorkspaceInvite) -> WorkspaceInvite:
        record = WorkspaceInviteRecord(
            workspace_id=invite.workspace_id,
            email=invite.email,
            role=invite.role,
            token=invite.token,
            expires_at=invite.expires_at,
            created_at=invite.created_at,
        )
        self._session.add(record)
        self._session.flush()
        invite.id = record.id
        return invite

    def get_by_token(self, token: str) -> WorkspaceInvite | None:
        record = self._session.scalar(
            select(WorkspaceInviteRecord).where(WorkspaceInviteRecord.token == token)
        )
        return self._to_domain(record) if record else None

    def list(self, workspace_id: int) -> list[WorkspaceInvite]:
        records = self._session.scalars(
            select(WorkspaceInviteRecord)
            .where(WorkspaceInviteRecord.workspace_id == workspace_id)
            .order_by(WorkspaceInviteRecord.created_at.desc())
        ).all()
        return [self._to_domain(r) for r in records]

    def delete(self, invite_id: int) -> None:
        record = self._session.get(WorkspaceInviteRecord, invite_id)
        if record:
            self._session.delete(record)


class SqlAlchemyTier2Repository:
    def __init__(self, session: Session, workspace_id: int = 1):
        self._session = session
        self._workspace_id = workspace_id

    def get_skip_track_ids(self, performance_id: int) -> set[int]:
        rows = self._session.scalars(
            select(SetPerformanceTrackRecord.track_id).where(
                SetPerformanceTrackRecord.performance_id == performance_id,
                SetPerformanceTrackRecord.crowd_response == "skip",
            )
        ).all()
        return set(rows)

    def record_performance(self, **fields) -> int:
        perf = SetPerformanceRecord(
            workspace_id=self._workspace_id,
            playlist_id=fields["playlist_id"],
            user_id=fields["user_id"],
            event_id=fields.get("event_id"),
            event_name=fields.get("event_name"),
            performed_at=fields["performed_at"],
            notes=fields.get("notes"),
            created_at=fields["created_at"],
        )
        self._session.add(perf)
        self._session.flush()
        for item in fields["tracks"]:
            self._session.add(
                SetPerformanceTrackRecord(
                    performance_id=perf.id,
                    track_id=item["track_id"],
                    position=item.get("position", 0),
                    crowd_response=item["crowd_response"],
                    notes=item.get("notes"),
                )
            )
        return perf.id or 0

    def crowd_analytics(self) -> dict:
        perf_ids = self._session.scalars(
            select(SetPerformanceRecord.id).where(
                SetPerformanceRecord.workspace_id == self._workspace_id
            )
        ).all()
        if not perf_ids:
            return {
                "total_performances": 0,
                "response_counts": {"fire": 0, "neutral": 0, "skip": 0},
                "bpm_bands": [],
                "top_fire_tracks": [],
                "key_transitions": [],
            }
        rows = self._session.execute(
            select(
                SetPerformanceTrackRecord.crowd_response,
                SetPerformanceTrackRecord.track_id,
                AudioAnalysisRecord.bpm,
            )
            .join(
                SetPerformanceRecord,
                SetPerformanceRecord.id == SetPerformanceTrackRecord.performance_id,
            )
            .outerjoin(
                AudioAnalysisRecord,
                AudioAnalysisRecord.track_id == SetPerformanceTrackRecord.track_id,
            )
            .where(SetPerformanceRecord.workspace_id == self._workspace_id)
        ).all()
        response_counts = {"fire": 0, "neutral": 0, "skip": 0}
        bpm_fire: dict[int, int] = {}
        fire_tracks: dict[int, int] = {}
        for row in rows:
            response_counts[row.crowd_response] = response_counts.get(row.crowd_response, 0) + 1
            if row.crowd_response == "fire" and row.bpm:
                bucket = int(row.bpm // 10) * 10
                bpm_fire[bucket] = bpm_fire.get(bucket, 0) + 1
                fire_tracks[row.track_id] = fire_tracks.get(row.track_id, 0) + 1
        return {
            "total_performances": len(perf_ids),
            "response_counts": response_counts,
            "bpm_bands": [
                {"bpm_min": k, "bpm_max": k + 9, "fire_count": v}
                for k, v in sorted(bpm_fire.items())
            ],
            "top_fire_tracks": sorted(fire_tracks.items(), key=lambda x: -x[1])[:10],
            "key_transitions": [],
        }

    def list_templates(self) -> list[dict]:
        records = self._session.scalars(
            select(SetTemplateRecord)
            .where(SetTemplateRecord.workspace_id == self._workspace_id)
            .order_by(SetTemplateRecord.name)
        ).all()
        return [_template_dict(r) for r in records]

    def create_template(self, **fields) -> dict:
        record = SetTemplateRecord(
            workspace_id=self._workspace_id,
            name=fields["name"],
            description=fields.get("description"),
            duration_minutes=fields["duration_minutes"],
            genre_constraints=fields.get("genre_constraints") or [],
            target_track_count=fields.get("target_track_count"),
            energy_profile=fields.get("energy_profile") or {},
            created_at=fields["created_at"],
        )
        self._session.add(record)
        self._session.flush()
        return _template_dict(record)

    def get_template(self, template_id: int) -> dict | None:
        record = self._session.get(SetTemplateRecord, template_id)
        if not record or record.workspace_id != self._workspace_id:
            return None
        return _template_dict(record)

    def list_events(self) -> list[dict]:
        records = self._session.scalars(
            select(EventRecord)
            .where(EventRecord.workspace_id == self._workspace_id)
            .order_by(EventRecord.created_at.desc())
        ).all()
        return [_event_dict(r) for r in records]

    def create_event(self, **fields) -> dict:
        record = EventRecord(
            workspace_id=self._workspace_id,
            name=fields["name"],
            venue=fields.get("venue"),
            date=fields.get("date"),
            duration_minutes=fields.get("duration_minutes"),
            genre_constraints=fields.get("genre_constraints") or [],
            template_id=fields.get("template_id"),
            playlist_id=fields.get("playlist_id"),
            created_by=fields.get("created_by"),
            created_at=fields["created_at"],
        )
        self._session.add(record)
        self._session.flush()
        return _event_dict(record)


def _template_dict(record: SetTemplateRecord) -> dict:
    return {
        "id": record.id,
        "name": record.name,
        "description": record.description,
        "duration_minutes": record.duration_minutes,
        "genre_constraints": record.genre_constraints or [],
        "target_track_count": record.target_track_count,
        "energy_profile": record.energy_profile or {},
        "created_at": record.created_at,
    }


def _event_dict(record: EventRecord) -> dict:
    return {
        "id": record.id,
        "name": record.name,
        "venue": record.venue,
        "date": record.date,
        "duration_minutes": record.duration_minutes,
        "genre_constraints": record.genre_constraints or [],
        "template_id": record.template_id,
        "playlist_id": record.playlist_id,
        "created_by": record.created_by,
        "created_at": record.created_at,
    }


def _to_crate(record: CrateRecord) -> Crate:
    return Crate(
        id=record.id,
        workspace_id=record.workspace_id,
        name=record.name,
        description=record.description,
        genre=record.genre,
        bpm_min=record.bpm_min,
        bpm_max=record.bpm_max,
        energy_focus=record.energy_focus,
        created_at=record.created_at,
        updated_at=record.updated_at,
        tracks=[
            CrateTrackEntry(
                id=item.id,
                track_id=item.track_id,
                notes=item.notes,
                added_at=item.added_at,
            )
            for item in record.tracks
        ],
    )


class SqlAlchemyCrateRepository:
    def __init__(self, session: Session, workspace_id: int = 1):
        self._session = session
        self._workspace_id = workspace_id

    def get(self, crate_id: int, workspace_id: int | None = None) -> Crate | None:
        wid = workspace_id if workspace_id is not None else self._workspace_id
        record = self._session.scalar(
            select(CrateRecord)
            .where(CrateRecord.id == crate_id, CrateRecord.workspace_id == wid)
            .options(selectinload(CrateRecord.tracks))
        )
        return _to_crate(record) if record else None

    def list(self, workspace_id: int | None = None) -> list[Crate]:
        wid = workspace_id if workspace_id is not None else self._workspace_id
        records = self._session.scalars(
            select(CrateRecord)
            .where(CrateRecord.workspace_id == wid)
            .options(selectinload(CrateRecord.tracks))
            .order_by(CrateRecord.updated_at.desc())
        ).all()
        return [_to_crate(record) for record in records]

    def add(self, crate: Crate) -> Crate:
        record = CrateRecord(
            workspace_id=crate.workspace_id,
            name=crate.name,
            description=crate.description,
            genre=crate.genre,
            bpm_min=crate.bpm_min,
            bpm_max=crate.bpm_max,
            energy_focus=crate.energy_focus,
            created_at=crate.created_at,
            updated_at=crate.updated_at,
        )
        self._session.add(record)
        self._session.flush()
        crate.id = record.id
        for entry in crate.tracks:
            row = CrateTrackRecord(
                crate_id=record.id,
                track_id=entry.track_id,
                notes=entry.notes,
                added_at=entry.added_at,
            )
            self._session.add(row)
        self._session.flush()
        return crate

    def save(self, crate: Crate) -> Crate:
        if crate.id is None:
            return self.add(crate)
        record = self._session.scalar(
            select(CrateRecord)
            .where(CrateRecord.id == crate.id)
            .options(selectinload(CrateRecord.tracks))
        )
        if record is None:
            return self.add(crate)
        record.name = crate.name
        record.description = crate.description
        record.genre = crate.genre
        record.bpm_min = crate.bpm_min
        record.bpm_max = crate.bpm_max
        record.energy_focus = crate.energy_focus
        record.updated_at = crate.updated_at
        record.tracks.clear()
        self._session.flush()
        for entry in crate.tracks:
            row = CrateTrackRecord(
                crate_id=record.id,
                track_id=entry.track_id,
                notes=entry.notes,
                added_at=entry.added_at,
            )
            self._session.add(row)
        self._session.flush()
        return crate

    def delete(self, crate_id: int, workspace_id: int | None = None) -> bool:
        wid = workspace_id if workspace_id is not None else self._workspace_id
        record = self._session.scalar(
            select(CrateRecord).where(CrateRecord.id == crate_id, CrateRecord.workspace_id == wid)
        )
        if not record:
            return False
        self._session.delete(record)
        return True
