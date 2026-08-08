#!/usr/bin/env python3
"""Thin sidecar invoked by the Electron desktop app."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from dj_library.application.services.desktop_agent import sync_folder_to_api, resolve_desktop_analyzer
from dj_library.bootstrap.container import build_container


def main() -> int:
    payload = json.loads(sys.argv[1])
    container = build_container()
    analyzer = resolve_desktop_analyzer(container.analyzer_registry)
    totals = {
        "discovered": 0,
        "inserted": 0,
        "updated": 0,
        "linked": 0,
        "skipped": 0,
        "failed": 0,
        "errors": [],
    }
    for folder in payload.get("folders", []):
        result = sync_folder_to_api(
            folder=Path(folder),
            api_url=payload["api_url"],
            token=payload["token"],
            analyzer=analyzer,
            recursive=payload.get("recursive", True),
        )
        for key in totals:
            if key == "errors":
                totals["errors"].extend(result.get("errors", []))
            else:
                totals[key] += result.get(key, 0)
    print(json.dumps(totals))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
