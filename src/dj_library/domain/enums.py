from enum import StrEnum


class SourceKind(StrEnum):
    LOCAL_FOLDER = "local_folder"
    CSV_MANIFEST = "csv_manifest"
    M3U_PLAYLIST = "m3u_playlist"
    REKORDBOX_XML = "rekordbox_xml"
    SPOTIFY_PLAYLIST = "spotify_playlist"
    SPOTIFY_LIKED = "spotify_liked"
    ITUNES_XML = "itunes_xml"
    DESKTOP_AGENT = "desktop_agent"


class ImportJobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    DRY_RUN = "dry_run"
    FAILED = "failed"
