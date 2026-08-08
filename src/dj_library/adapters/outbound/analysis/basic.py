from pathlib import Path

from mutagen import File as MutagenFile

from dj_library.application.models import AnalysisResult


class BasicMetadataAnalyzer:
    name = "basic"
    version = "1.0"

    def analyze(self, path: Path) -> AnalysisResult:
        audio = MutagenFile(path, easy=True)
        embedded: dict[str, str] = {}
        duration = None
        if audio is not None:
            for source_key, target_key in (
                ("title", "title"),
                ("artist", "artist"),
                ("album", "album"),
                ("genre", "genre"),
            ):
                values = audio.get(source_key)
                if values:
                    embedded[target_key] = str(values[0])
            info = getattr(audio, "info", None)
            duration = float(info.length) if info and getattr(info, "length", None) else None
        return AnalysisResult(
            pipeline=self.name,
            pipeline_version=self.version,
            embedded=embedded,
            duration_seconds=duration,
        )
