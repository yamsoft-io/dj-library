from pathlib import Path
from xml.etree import ElementTree as ET

from dj_library.adapters.outbound.exporters.rekordbox_xml import RekordboxXmlExporter
from dj_library.domain.entities import Track, TrackLocation


def test_rekordbox_export_is_an_adapter(tmp_path: Path):
    track = Track(id=1, title="Track", artist="Artist")
    track.locations.append(
        TrackLocation(source_id=1, uri=(tmp_path / "track.mp3").as_uri())
    )
    destination = tmp_path / "rekordbox.xml"
    RekordboxXmlExporter().export([track], destination, "Test")
    root = ET.parse(destination).getroot()
    assert root.find("COLLECTION/TRACK").attrib["Name"] == "Track"
    assert root.find("PLAYLISTS/NODE/NODE").attrib["Name"] == "Test"
