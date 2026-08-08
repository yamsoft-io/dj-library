from pathlib import Path
from xml.etree import ElementTree as ET

from dj_library.domain.entities import Track


class RekordboxXmlExporter:
    format = "rekordbox_xml"

    def export(self, tracks: list[Track], destination: Path, playlist_name: str) -> Path:
        destination.parent.mkdir(parents=True, exist_ok=True)
        root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
        ET.SubElement(root, "PRODUCT", Name="DJ Library Copilot", Version="0.2.0", Company="Open")
        collection = ET.SubElement(root, "COLLECTION", Entries=str(len(tracks)))

        exported: list[tuple[Track, str]] = []
        for track in tracks:
            location = next((item.uri for item in track.locations if item.available), None)
            if not location and track.locations:
                location = track.locations[0].uri
            if not location:
                continue
            track_key = str(track.id or len(exported) + 1)
            attrs = {
                "TrackID": track_key,
                "Name": track.title,
                "Location": location,
            }
            if track.artist:
                attrs["Artist"] = track.artist
            if track.album:
                attrs["Album"] = track.album
            if track.genre:
                attrs["Genre"] = track.genre
            if track.duration_seconds is not None:
                attrs["TotalTime"] = str(int(track.duration_seconds))
            if track.effective_bpm is not None:
                attrs["AverageBpm"] = f"{track.effective_bpm:.2f}"
            if track.effective_key:
                attrs["Tonality"] = track.effective_key
            ET.SubElement(collection, "TRACK", attrs)
            exported.append((track, track_key))

        playlists = ET.SubElement(root, "PLAYLISTS")
        root_node = ET.SubElement(playlists, "NODE", Type="0", Name="ROOT", Count="1")
        playlist = ET.SubElement(
            root_node,
            "NODE",
            Name=playlist_name,
            Type="1",
            KeyType="0",
            Entries=str(len(exported)),
        )
        for _, track_key in exported:
            ET.SubElement(playlist, "TRACK", Key=track_key)

        tree = ET.ElementTree(root)
        ET.indent(tree, space="  ")
        tree.write(destination, encoding="utf-8", xml_declaration=True)
        return destination
