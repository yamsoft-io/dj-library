from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.services.usage import enforce_source_limit
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind
from dj_library.domain.exceptions import NotFoundError, ValidationError


class CreateSource:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        *,
        name: str,
        kind: SourceKind,
        location: str,
        config: dict,
        enabled: bool = True,
    ) -> LibrarySource:
        if not name.strip():
            raise ValidationError("Source name is required")
        if not location.strip():
            raise ValidationError("Source location is required")
        with self._uow_factory() as uow:
            enforce_source_limit(uow)
            source = LibrarySource(
                name=name.strip(),
                kind=kind,
                location=location.strip(),
                config=config,
                enabled=enabled,
                workspace_id=uow.workspace_id,
            )
            uow.sources.add(source)
            uow.commit()
        return source


class ListSources:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> list[LibrarySource]:
        with self._uow_factory() as uow:
            return uow.sources.list(uow.workspace_id)


class GetSource:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, source_id: int) -> LibrarySource:
        with self._uow_factory() as uow:
            source = uow.sources.get(source_id)
            if not source:
                raise NotFoundError(f"Source {source_id} was not found")
            return source


class UpdateSource:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        source_id: int,
        *,
        name: str | None = None,
        location: str | None = None,
        config: dict | None = None,
        enabled: bool | None = None,
        supplied_fields: set[str],
    ) -> LibrarySource:
        with self._uow_factory() as uow:
            source = uow.sources.get(source_id)
            if not source:
                raise NotFoundError(f"Source {source_id} was not found")
            if "name" in supplied_fields:
                if not name or not name.strip():
                    raise ValidationError("Source name is required")
                source.name = name.strip()
            if "location" in supplied_fields:
                if not location or not location.strip():
                    raise ValidationError("Source location is required")
                source.location = location.strip()
            if "config" in supplied_fields:
                source.config = config or {}
            if "enabled" in supplied_fields:
                source.enabled = bool(enabled)
            from dj_library.domain.entities import utc_now
            source.updated_at = utc_now()
            uow.sources.save(source)
            uow.commit()
            return source
