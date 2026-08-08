# Migration from the first starter

Version 0.2 is a structural rewrite, not an in-place patch.

## Important changes

- Package root changed from `app` to `src/dj_library`.
- SQLAlchemy models moved out of the domain.
- REST paths changed from `/api/...` to versioned `/api/v1/...`.
- Imports now use registered sources and durable import jobs.
- A canonical track can have multiple locations.
- rekordbox is both an optional XML source and an export adapter.
- The worker is a separate process from the API.

## Data migration recommendation

Do not copy the old SQLite file into this version because the schema is different.

1. Export a CSV from the old database or use the original audio folders as sources.
2. Register the folder, CSV, M3U, or rekordbox XML as a source.
3. Queue an import job.
4. Reapply any subjective manual metadata through CSV or the metadata API.

The original audio files remain the source of truth; this application rebuilds its catalog.
