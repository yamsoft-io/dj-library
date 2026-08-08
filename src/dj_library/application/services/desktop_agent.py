from __future__ import annotations

import json
import uuid
from pathlib import Path

import httpx

from dj_library.adapters.outbound.analysis.sha256_hasher import Sha256ContentHasher
from dj_library.adapters.outbound.sources.local_folder import LocalFolderSourceReader
from dj_library.application.models import AnalysisResult
from dj_library.bootstrap.registry import AdapterRegistry
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind
from dj_library.domain.exceptions import AdapterNotFoundError


DEFAULT_DEVICE_CONFIG = Path.home() / ".dj-library" / "device.json"
SYNC_BATCH_SIZE = 100


def resolve_desktop_analyzer(analyzer_registry: AdapterRegistry):
    """Prefer on-device librosa analysis; never use external API clients here."""
    try:
        import librosa  # noqa: F401

        return analyzer_registry.get("librosa")
    except (ImportError, AdapterNotFoundError, RuntimeError):
        return analyzer_registry.get("basic")


def load_or_create_device_id(config_path: Path = DEFAULT_DEVICE_CONFIG) -> tuple[str, str | None]:
    if config_path.exists():
        payload = json.loads(config_path.read_text(encoding="utf-8"))
        device_id = payload.get("device_id")
        device_name = payload.get("device_name")
        if device_id:
            return device_id, device_name
    device_id = str(uuid.uuid4())
    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps({"device_id": device_id}, indent=2),
        encoding="utf-8",
    )
    return device_id, None


def infer_artist_from_path(path: Path, root: Path) -> str | None:
    try:
        relative = path.parent.relative_to(root)
    except ValueError:
        return None
    parts = [part for part in relative.parts if part not in (".", "..")]
    if not parts:
        return None
    return parts[0]


def infer_album_from_path(path: Path, root: Path) -> str | None:
    try:
        relative = path.parent.relative_to(root)
    except ValueError:
        return None
    parts = [part for part in relative.parts if part not in (".", "..")]
    if len(parts) >= 2:
        return parts[1]
    return None


def discover_audio_files(folder: Path, recursive: bool = True) -> list[Path]:
    source = LibrarySource(
        name="desktop-scan",
        kind=SourceKind.LOCAL_FOLDER,
        location=str(folder),
        config={"recursive": recursive},
    )
    reader = LocalFolderSourceReader()
    return [
        candidate.local_path
        for candidate in reader.discover(source)
        if candidate.local_path is not None
    ]


def analysis_to_payload(result: AnalysisResult) -> dict:
    pipeline = result.pipeline
    if not pipeline.startswith("desktop-"):
        pipeline = f"desktop-{pipeline}"
    return {
        "pipeline": pipeline,
        "pipeline_version": result.pipeline_version,
        "bpm": result.bpm,
        "bpm_confidence": result.bpm_confidence,
        "musical_key": result.musical_key,
        "key_confidence": result.key_confidence,
        "loudness_db": result.loudness_db,
        "energy": result.energy,
        "duration_seconds": result.duration_seconds,
    }


def build_track_payload(path: Path, analyzer, hasher: Sha256ContentHasher, root: Path) -> dict:
    analysis_result = analyzer.analyze(path)
    embedded = analysis_result.embedded
    artist = embedded.get("artist") or infer_artist_from_path(path, root)
    album = embedded.get("album") or infer_album_from_path(path, root)
    return {
        "content_hash": hasher.hash(path),
        "local_path": str(path.resolve()),
        "title": embedded.get("title") or path.stem,
        "artist": artist,
        "album": album,
        "genre": embedded.get("genre"),
        "duration_seconds": analysis_result.duration_seconds,
        "analysis": analysis_to_payload(analysis_result),
        "external_metadata": {
            "file_size_bytes": path.stat().st_size,
            "relative_path": str(path.resolve().relative_to(root)),
        },
    }


def push_sync_batch(
    *,
    api_url: str,
    token: str,
    device_id: str,
    device_name: str | None,
    source_name: str | None,
    tracks: list[dict],
) -> dict:
    response = httpx.post(
        f"{api_url.rstrip('/')}/api/v1/agent/sync",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "device_id": device_id,
            "device_name": device_name,
            "source_name": source_name,
            "tracks": tracks,
        },
        timeout=120.0,
    )
    if response.is_error:
        raise RuntimeError(f"Sync failed ({response.status_code}): {response.text}")
    return response.json()


def sync_folder_to_api(
    *,
    folder: Path,
    api_url: str,
    token: str,
    analyzer,
    device_id: str | None = None,
    device_name: str | None = None,
    recursive: bool = True,
    on_progress=None,
) -> dict:
    resolved_device_id, stored_name = load_or_create_device_id()
    if device_id:
        resolved_device_id = device_id
    resolved_device_name = device_name or stored_name

    hasher = Sha256ContentHasher()
    resolved_root = folder.expanduser().resolve()
    files = discover_audio_files(resolved_root, recursive=recursive)
    totals = {
        "discovered": len(files),
        "inserted": 0,
        "updated": 0,
        "linked": 0,
        "skipped": 0,
        "failed": 0,
        "errors": [],
    }

    batch: list[dict] = []
    for index, path in enumerate(files, start=1):
        try:
            batch.append(build_track_payload(path, analyzer, hasher, resolved_root))
        except Exception as exc:
            totals["failed"] += 1
            totals["errors"].append(f"{path}: {exc}")
            continue

        if len(batch) >= SYNC_BATCH_SIZE or index == len(files):
            if not batch:
                continue
            result = push_sync_batch(
                api_url=api_url,
                token=token,
                device_id=resolved_device_id,
                device_name=resolved_device_name,
                source_name=str(resolved_root),
                tracks=batch,
            )
            for key in ("inserted", "updated", "linked", "skipped", "failed"):
                totals[key] += result.get(key, 0)
            totals["errors"].extend(result.get("errors", []))
            batch = []
            if on_progress:
                on_progress(index, len(files), totals)

    return totals
