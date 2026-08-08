from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from dj_library.bootstrap.container import Container, build_container
from dj_library.domain.exceptions import AdapterNotFoundError, NotFoundError, ValidationError

from .routes.agent import router as agent_router
from .routes.billing import router as billing_router
from .routes.crates import router as crates_router
from .routes.dig import router as dig_router
from .routes.exports import router as exports_router
from .routes.imports import router as imports_router
from .routes.mix import router as mix_router
from .routes.playlists import auth_router, router as playlists_router
from .routes.product import router as product_router
from .routes.sets import router as sets_router
from .routes.profile import auth_ext_router, public_router as public_profile_router, router as profile_router
from .routes.shared import router as shared_router
from .routes.spotify import router as spotify_router
from .routes.sources import router as sources_router
from .routes.system import router as system_router
from .routes.tracks import router as tracks_router
from .routes.tier2 import router as tier2_router
from .routes.workspace import router as workspace_router


def _init_sentry(dsn: str) -> None:
    if not dsn:
        return
    try:
        import sentry_sdk
        from sentry_sdk.integrations.fastapi import FastApiIntegration

        sentry_sdk.init(dsn=dsn, integrations=[FastApiIntegration()])
    except ImportError:
        pass


def create_app(container: Container | None = None) -> FastAPI:
    container = container or build_container()
    _init_sentry(container.settings.sentry_dsn)
    app = FastAPI(
        title="DJ Library Copilot API",
        version="0.2.0",
        description="Backend-only, hexagonal DJ library catalog and bulk-ingestion API.",
    )
    app.state.container = container
    app.add_middleware(
        CORSMiddleware,
        allow_origins=container.settings.parsed_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(NotFoundError)
    async def handle_not_found(_: Request, exc: NotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ValidationError)
    async def handle_validation(_: Request, exc: ValidationError):
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.exception_handler(AdapterNotFoundError)
    async def handle_adapter(_: Request, exc: AdapterNotFoundError):
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    prefix = "/api/v1"
    app.include_router(system_router, prefix=prefix)
    app.include_router(auth_router, prefix=prefix)
    app.include_router(auth_ext_router, prefix=prefix)
    app.include_router(sources_router, prefix=prefix)
    app.include_router(agent_router, prefix=prefix)
    app.include_router(imports_router, prefix=prefix)
    app.include_router(tracks_router, prefix=prefix)
    app.include_router(mix_router, prefix=prefix)
    app.include_router(playlists_router, prefix=prefix)
    app.include_router(sets_router, prefix=prefix)
    app.include_router(crates_router, prefix=prefix)
    app.include_router(dig_router, prefix=prefix)
    app.include_router(product_router, prefix=prefix)
    app.include_router(shared_router, prefix=prefix)
    app.include_router(public_profile_router, prefix=prefix)
    app.include_router(spotify_router, prefix=prefix)
    app.include_router(exports_router, prefix=prefix)
    app.include_router(billing_router, prefix=prefix)
    app.include_router(profile_router, prefix=prefix)
    app.include_router(workspace_router, prefix=prefix)
    app.include_router(tier2_router, prefix=prefix)
    return app
