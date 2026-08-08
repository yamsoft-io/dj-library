# Architecture decisions

## Why hexagonal architecture here

The product has several independently changing edges:

- local folders, manifests, rekordbox XML, and future cloud sources;
- SQLite for a local user and PostgreSQL for a hosted service;
- basic metadata parsing and more expensive audio-analysis pipelines;
- rekordbox today and other DJ platforms later;
- REST today and potentially desktop IPC or GraphQL later.

Those are adapters. The stable center is catalog ingestion, metadata precedence, import-job state,
manual overrides, and export orchestration.

## Project boundaries

### Domain

Pure Python dataclasses, enums, and methods. No SQLAlchemy, FastAPI, Pydantic, filesystem access,
or network access.

### Application

Use cases and port protocols. The application defines what it needs from persistence, data-source
readers, analyzers, hashing, and exporters.

### Inbound adapters

HTTP, CLI, and worker processes translate external input into application commands.

### Outbound adapters

SQLAlchemy repositories, data-source readers, analyzers, and exporters implement application
ports.

## Canonical track versus track location

A track is the canonical catalog record. A location is where one source currently exposes it.
This supports multiple folders, manifests, external drives, or future cloud sources without tying
identity to a pathname.

The current deduplication order is:

1. existing location URI;
2. SHA-256 content hash;
3. new canonical track.

Acoustic fingerprints can be added later as another identity adapter.

## API stability

The REST contract is versioned at `/api/v1`. HTTP schemas belong to the HTTP adapter rather than
the application layer. OpenAPI allows a separate frontend repository to generate a typed client.

## Import-job execution

HTTP only creates jobs. A worker claims and runs them. This prevents long-running folder scans from
being coupled to request timeouts and supports resumable operational workflows.
