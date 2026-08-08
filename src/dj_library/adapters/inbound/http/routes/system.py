from fastapi import APIRouter, Depends

from dj_library.adapters.inbound.http.dependencies import get_container
from dj_library.adapters.inbound.http.schemas import AdapterResponse, AppConfigResponse
from dj_library.bootstrap.container import Container

router = APIRouter(tags=["system"])


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/config", response_model=AppConfigResponse)
def app_config(container: Container = Depends(get_container)):
    return AppConfigResponse(
        require_auth=container.settings.require_auth,
        spotify_configured=bool(
            container.settings.spotify_client_id and container.settings.spotify_client_secret
        ),
    )


@router.get("/adapters", response_model=AdapterResponse)
def adapters(container: Container = Depends(get_container)):
    return AdapterResponse(
        sources=container.source_registry.available(),
        analyzers=container.analyzer_registry.available(),
        exporters=container.exporter_registry.available(),
    )
