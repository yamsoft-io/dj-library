from pathlib import Path

from dj_library.domain.entities import Track


class M3uExporter:
    format = "m3u"

    def export(self, tracks: list[Track], destination: Path, playlist_name: str) -> Path:
        del playlist_name
        destination.parent.mkdir(parents=True, exist_ok=True)
        lines = ["#EXTM3U"]
        for track in tracks:
            location = next((item.uri for item in track.locations if item.available), None)
            if location:
                lines.append(location)
        destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return destination
