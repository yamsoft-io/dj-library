# DJ Library Desktop Companion

Electron shell for scanning local music folders and syncing metadata + on-device analysis to the SaaS API.

## Prerequisites

- From repo root: `pip install -e ".[audio]"` (creates `.venv` with httpx, librosa, etc.)
- API server running (local or hosted)
- JWT from `POST /api/v1/auth/login`

The Electron app automatically uses `.venv/bin/python` when present and prefers **librosa** for on-device BPM/key analysis (no external API calls during sync).

## Development

```bash
cd desktop
npm install
npm start
```

The app spawns `desktop/sidecar/sync.py`, which reuses `djlib agent sync` logic via `desktop_agent` service.

## CLI alternative

```bash
djlib agent sync --folder ~/Music --api-url http://127.0.0.1:8000 --token <jwt>
```

## Packaging (future)

Use `electron-builder` plus PyInstaller for the Python sidecar to ship `.exe` / `.dmg` downloads from the SaaS app.
