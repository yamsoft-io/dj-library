# Adding adapters

## New data source

1. Implement `SourceReaderPort` from `application/ports/sources.py`.
2. Give it a unique `kind` matching a `SourceKind` value.
3. Yield `TrackCandidate` objects.
4. Register it in `bootstrap/container.py`.
5. Add a reader test using a temporary source.

The API automatically reports registered adapters through `GET /api/v1/adapters`.

## New analyzer

1. Implement `AnalyzerPort`.
2. Set stable `name` and versioned `version` values.
3. Return `AnalysisResult` without persisting directly.
4. Register the analyzer in the container.

Changing an algorithm requires a new version so old results remain traceable.

## New DJ-platform export

1. Implement `ExporterPort` from `application/ports/exporters.py`.
2. Keep platform-specific fields and serialization in the adapter.
3. Register it in the exporter registry.

Do not add rekordbox, Serato, Traktor, or Mixxx fields to the domain track model.

## New persistence technology

Implement `UnitOfWorkPort` and its repository ports. Application use cases do not know whether the
storage is SQLAlchemy, DynamoDB, files, or an external service.
