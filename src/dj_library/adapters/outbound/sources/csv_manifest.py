import csv
from pathlib import Path

from dj_library.application.models import TrackCandidate
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind

from .common import path_to_uri, resolve_path


def _float(value):
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


class CsvManifestSourceReader:
    kind = SourceKind.CSV_MANIFEST

    def discover(self, source: LibrarySource):
        manifest = Path(source.location).expanduser().resolve()
        with manifest.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                raw = (row.get("location") or row.get("path") or "").strip()
                beatport_id = (row.get("beatport_id") or "").strip()
                if not raw and beatport_id:
                    uri = f"beatport:track:{beatport_id}"
                    local_path = None
                elif not raw:
                    continue
                elif "://" in raw:
                    uri = raw
                    local_path = None
                else:
                    local_path = resolve_path(raw, manifest.parent)
                    uri = path_to_uri(local_path)
                yield TrackCandidate(
                    uri=uri,
                    local_path=local_path,
                    title=(row.get("title") or "").strip() or None,
                    artist=(row.get("artist") or "").strip() or None,
                    album=(row.get("album") or "").strip() or None,
                    genre=(row.get("genre") or "").strip() or None,
                    bpm=_float(row.get("bpm")),
                    musical_key=(row.get("key") or "").strip() or None,
                    duration_seconds=_float(row.get("duration_seconds")),
                    source_fingerprint=(
                        (row.get("content_hash") or "").strip()
                        or (f"beatport:{beatport_id}" if beatport_id else None)
                    ),
                )
