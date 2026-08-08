from __future__ import annotations

import tempfile
from pathlib import Path

import httpx

from dj_library.application.models import AnalysisResult


def analyze_preview_url(url: str, analyzer) -> AnalysisResult:
    with httpx.stream("GET", url, timeout=30.0, follow_redirects=True) as response:
        response.raise_for_status()
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            for chunk in response.iter_bytes():
                tmp.write(chunk)
            path = Path(tmp.name)
    try:
        result = analyzer.analyze(path)
    finally:
        path.unlink(missing_ok=True)
    result.pipeline = f"preview:{result.pipeline}"
    return result
