# DJ Library Copilot Backend

BPM and key data from [GetSongBPM](https://getsongbpm.com).

A backend-only DJ music catalog built with **hexagonal architecture (ports and adapters)**.
It is not tied to Ableton, a frontend framework, or a single DJ platform.

The current performance target is Pioneer/AlphaTheta through rekordbox-compatible XML, but
rekordbox is only an outbound adapter. The core library remains vendor-neutral.

## Framework choice

This project keeps **Python + FastAPI** because the difficult part of this product is audio and
metadata processing. Python has the strongest practical ecosystem for that work, while FastAPI
provides a typed, versioned REST API and OpenAPI document that any frontend can consume.

FastAPI and SQLAlchemy exist only in adapters. Domain and application code do not import them.
That lets you replace the HTTP framework, database, analyzer, source, or DJ exporter without
rewriting the use cases.

## Architecture

```text
src/dj_library/
├── domain/                    Pure entities and rules
├── application/
│   ├── ports/                 Interfaces required by use cases
│   └── use_cases/             Application orchestration
├── adapters/
│   ├── inbound/
│   │   ├── http/              FastAPI REST adapter for a future frontend
│   │   ├── cli.py             Administrative CLI adapter
│   │   └── worker.py          Persistent bulk-import worker
│   └── outbound/
│       ├── persistence/       SQLAlchemy/SQLite/PostgreSQL adapter
│       ├── sources/           Folder, CSV, M3U, rekordbox XML readers
│       ├── analysis/          Metadata/audio analyzers
│       └── exporters/         rekordbox XML and M3U exporters
└── bootstrap/                 Configuration and dependency composition
```

Dependency direction:

```text
HTTP / CLI / worker ──▶ application use cases ──▶ ports ◀── adapters
                                  │
                                  ▼
                               domain
```

## Multiple data sources

A source is registered once and imported many times. Built-in source adapters:

- `local_folder`: recursively scans audio files
- `csv_manifest`: mass imports or corrects metadata from CSV
- `m3u_playlist`: imports track locations from M3U/M3U8
- `rekordbox_xml`: imports an existing rekordbox XML collection

A canonical track can have multiple locations. A matching SHA-256 content hash joins the same
file from different sources instead of creating another canonical track.

## Bulk-load design

The REST API creates a durable import job in the database. A separate worker claims queued jobs,
processes them with savepoints, commits in batches, records progress and per-track failures, and reconciles locations that disappeared from a successfully rescanned source.
The frontend can poll job status without keeping an HTTP request open.

```text
POST /api/v1/import-jobs
          ↓
    queued database job
          ↓
       worker process
          ↓
source adapter → analyzer → catalog repositories
```

This is safer for large collections than doing the complete scan in the request thread.

## API ports for a frontend

The backend exposes versioned endpoints under `/api/v1`:

- `GET/POST/PATCH /sources`
- `POST /import-jobs`
- `GET /import-jobs` and `GET /import-jobs/{id}`
- `GET /tracks` and `GET /tracks/{id}`
- `PATCH /tracks/{id}/metadata`
- `GET /adapters`
- `POST /exports`
- `GET /health`

OpenAPI is available at `/openapi.json`; interactive docs are at `/docs`. A generated contract snapshot is included at `openapi/dj-library-api-v1.json`.
CORS origins are configurable for a separate React, Vue, Svelte, native, or mobile frontend.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[dev,audio]'
cp .env.example .env

djlib init-db
uvicorn dj_library.adapters.inbound.http.app:create_app --factory --reload
```

Run the persistent import worker in another terminal:

```bash
source .venv/bin/activate
djlib-worker run
```

## Register and import a source

```bash
djlib source-add \
  --name "Main DJ Library" \
  --kind local_folder \
  --location "/Users/you/Music/DJ Library" \
  --config '{"recursive": true}'
```

The command prints the source ID. Queue it:

```bash
djlib import-source 1
```

Or queue and process it immediately in the CLI process:

```bash
djlib import-source 1 --run-now
```

## API example

Register a source:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/sources \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Main DJ Library",
    "kind": "local_folder",
    "location": "/Users/you/Music/DJ Library",
    "config": {"recursive": true}
  }'
```

Queue a mass import:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/import-jobs \
  -H 'Content-Type: application/json' \
  -d '{"source_id": 1, "analyze": true, "batch_size": 250}'
```

A frontend should poll `GET /api/v1/import-jobs/{id}`.

## CSV format

Only `path` or `location` is required. Optional columns:

```csv
path,title,artist,album,genre,bpm,key,duration_seconds
/Users/you/Music/track.mp3,Track,Artist,Album,House,124.0,8A,360
```

CSV values take precedence over embedded tags. This makes the adapter useful for mass corrections
and migrations from other catalog systems.

## rekordbox workflow

Export all catalog tracks:

```bash
djlib export --format rekordbox_xml --destination ./exports/rekordbox.xml
```

The exporter writes public rekordbox XML rather than modifying rekordbox's private database.
Cue points and beat-grid edits should remain in rekordbox until a supported round-trip adapter is
implemented.

## Adding another source

Implement `SourceReaderPort` and register it in `bootstrap/container.py`. The use cases and API do
not change. Possible future adapters include S3, Azure Blob Storage, Google Drive, an HTTP catalog,
or a direct MusicBrainz enrichment source.

See `docs/ADDING_ADAPTERS.md`.

## Current constraints

- SQLite is good for one local user and one worker. Use PostgreSQL for multiple users or workers.
- The starter uses table creation for development; add Alembic migrations before production.
- The worker claim is database-backed, but large multi-worker deployments should add stronger
  lease/heartbeat handling.
- The basic analyzer reads tags and duration. Librosa adds BPM, loudness, and energy, but does not
  claim production-quality key or phrase detection.
