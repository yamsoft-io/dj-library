from pathlib import Path
from urllib.parse import unquote, urlparse
from xml.etree import ElementTree as ET

from dj_library.application.models import TrackCandidate
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind


def _float(value):
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


class RekordboxXmlSourceReader:
    kind = SourceKind.REKORDBOX_XML

    def discover(self, source: LibrarySource):
        document = Path(source.location).expanduser().resolve()
        root = ET.parse(document).getroot()
        collection = root.find("COLLECTION")
        if collection is None:
            return
        for node in collection.findall("TRACK"):
            uri = node.attrib.get("Location")
            if not uri:
                continue
            parsed = urlparse(uri)
            local_path = Path(unquote(parsed.path)) if parsed.scheme == "file" else None
            yield TrackCandidate(
                uri=uri,
                local_path=local_path,
                title=node.attrib.get("Name"),
                artist=node.attrib.get("Artist"),
                album=node.attrib.get("Album"),
                genre=node.attrib.get("Genre"),
                bpm=_float(node.attrib.get("AverageBpm")),
                musical_key=node.attrib.get("Tonality"),
                duration_seconds=_float(node.attrib.get("TotalTime")),
                extra={"rekordbox_track_id": node.attrib.get("TrackID")},
            )
