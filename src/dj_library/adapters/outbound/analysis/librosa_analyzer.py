from pathlib import Path

from dj_library.application.models import AnalysisResult

from .basic import BasicMetadataAnalyzer


class LibrosaAnalyzer:
    name = "librosa"
    version = "1.0"

    def analyze(self, path: Path) -> AnalysisResult:
        try:
            import librosa
            import numpy as np
        except ImportError as exc:
            raise RuntimeError("Install the audio extra: pip install -e '.[audio]'") from exc

        basic = BasicMetadataAnalyzer().analyze(path)
        y, sample_rate = librosa.load(path, sr=None, mono=True)
        tempo, _ = librosa.beat.beat_track(y=y, sr=sample_rate)
        rms = librosa.feature.rms(y=y)[0]
        loudness = float(librosa.amplitude_to_db(rms, ref=1.0).mean()) if len(rms) else None
        energy = float(np.clip(np.mean(rms) * 10.0, 0.0, 1.0)) if len(rms) else None
        musical_key = _estimate_musical_key(y, sample_rate)
        return AnalysisResult(
            pipeline=self.name,
            pipeline_version=self.version,
            embedded=basic.embedded,
            bpm=float(np.asarray(tempo).reshape(-1)[0]),
            bpm_confidence=None,
            musical_key=musical_key,
            loudness_db=loudness,
            energy=energy,
            duration_seconds=basic.duration_seconds,
        )


def _estimate_musical_key(y, sample_rate: int) -> str | None:
    import librosa
    import numpy as np

    from dj_library.application.services.pitch_notation import spotify_pitch_to_camelot

    chroma = librosa.feature.chroma_cqt(y=y, sr=sample_rate)
    chroma_mean = np.mean(chroma, axis=1)
    major = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
    minor = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
    scores = []
    for i in range(12):
        scores.append((np.corrcoef(chroma_mean, np.roll(major, i))[0, 1], i, 1))
        scores.append((np.corrcoef(chroma_mean, np.roll(minor, i))[0, 1], i, 0))
    best = max(scores, key=lambda item: item[0])
    if best[0] < 0:
        return None
    return spotify_pitch_to_camelot(best[1], best[2])
