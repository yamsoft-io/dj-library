import plistlib
from pathlib import Path
from urllib.parse import unquote, urlparse

from dj_library.application.models import TrackCandidate
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind


def _float(value):
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _int(value):
    try:
        return int(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _is_streaming_only(kind: str | None) -> bool:
    if not kind:
        return False
    lowered = kind.lower()
    return any(
        marker in lowered
        for marker in ("apple music", "matched", "icloud", "url", "protected aac audio file")
    )


class ItunesXmlSourceReader:
    kind = SourceKind.ITUNES_XML

    def discover(self, source: LibrarySource):
        document = Path(source.location).expanduser().resolve()
        with document.open("rb") as handle:
            payload = plistlib.load(handle)
        tracks = payload.get("Tracks") or {}
        for track in tracks.values():
            if not isinstance(track, dict):
                continue
            location = track.get("Location")
            if not location:
                continue
            kind = track.get("Kind")
            if _is_streaming_only(str(kind) if kind is not None else None):
                continue

            parsed = urlparse(location)
            local_path = None
            if parsed.scheme == "file":
                local_path = Path(unquote(parsed.path))

            persistent_id = track.get("Persistent ID")
            total_time_ms = _int(track.get("Total Time"))
            duration_seconds = total_time_ms / 1000.0 if total_time_ms is not None else None

            yield TrackCandidate(
                uri=location,
                local_path=local_path,
                title=track.get("Name"),
                artist=track.get("Artist"),
                album=track.get("Album"),
                genre=track.get("Genre"),
                bpm=_float(track.get("BPM")),
                duration_seconds=duration_seconds,
                source_fingerprint=(
                    f"itunes:{persistent_id}" if persistent_id else None
                ),
                extra={
                    "itunes_persistent_id": persistent_id,
                    "itunes_track_id": track.get("Track ID"),
                    "play_count": track.get("Play Count"),
                    "rating": track.get("Rating"),
                    "kind": kind,
                    "album_artist": track.get("Album Artist"),
                    "composer": track.get("Composer"),
                    "year": track.get("Year"),
                },
            )
