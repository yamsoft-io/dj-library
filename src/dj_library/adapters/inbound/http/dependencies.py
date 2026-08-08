from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from dj_library.application.context import WorkspaceContext
from dj_library.application.use_cases.auth import decode_access_token, role_at_least
from dj_library.bootstrap.container import Container
from dj_library.adapters.outbound.persistence.unit_of_work import SqlAlchemyUnitOfWorkFactory

_PUBLIC_PATH_PREFIXES = (
    "/api/v1/health",
    "/api/v1/config",
    "/api/v1/auth/register",
    "/api/v1/auth/login",
    "/api/v1/auth/password-reset/request",
    "/api/v1/auth/password-reset/confirm",
    "/api/v1/auth/oauth",
    "/api/v1/auth/verify-email",
    "/api/v1/dj/",
    "/api/v1/shared/",
    "/openapi.json",
    "/api/v1/billing/webhook",
    "/redoc",
)


def get_container(request: Request) -> Container:
    return request.app.state.container


def _is_public_path(path: str) -> bool:
    return any(path.startswith(prefix) for prefix in _PUBLIC_PATH_PREFIXES)


def _resolve_member_role(container: Container, user_id: int, workspace_id: int) -> str:
    with container.uow_factory.with_workspace(workspace_id)() as uow:
        member = uow.workspace_members.get(workspace_id, user_id)
        if not member:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this workspace",
            )
        return member.role


def get_workspace_context(request: Request, container: Container = Depends(get_container)) -> WorkspaceContext:
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth.removeprefix("Bearer ").strip()
        try:
            payload = decode_access_token(
                token,
                container.settings.jwt_secret,
                container.settings.jwt_algorithm,
            )
            user_id = int(payload["sub"])
            workspace_id = int(payload["workspace_id"])
            role = _resolve_member_role(container, user_id, workspace_id)
            return WorkspaceContext(
                workspace_id=workspace_id,
                user_id=user_id,
                role=role,
            )
        except HTTPException:
            raise
        except Exception:
            if container.settings.require_auth:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired token",
                ) from None
    if container.settings.require_auth and not _is_public_path(request.url.path):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return WorkspaceContext(workspace_id=container.default_workspace_id)


def get_uow_factory(
    context: WorkspaceContext = Depends(get_workspace_context),
    container: Container = Depends(get_container),
) -> SqlAlchemyUnitOfWorkFactory:
    factory = container.uow_factory
    if context.workspace_id != container.default_workspace_id:
        factory = factory.with_workspace(context.workspace_id)
    elif context.user_id is not None:
        factory = factory.with_workspace(context.workspace_id)
    if context.user_id is not None:
        factory = factory.with_user(context.user_id)
    return factory


def require_user(context: WorkspaceContext = Depends(get_workspace_context)) -> WorkspaceContext:
    if context.user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return context


def _require_role(minimum: str):
    def _dependency(context: WorkspaceContext = Depends(get_workspace_context)) -> WorkspaceContext:
        if context.user_id is None:
            return context
        if not role_at_least(context.role, minimum):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires {minimum} role or higher",
            )
        return context

    return _dependency


require_editor = _require_role("editor")
require_admin = _require_role("admin")

UowFactory = Annotated[SqlAlchemyUnitOfWorkFactory, Depends(get_uow_factory)]
WorkspaceCtx = Annotated[WorkspaceContext, Depends(get_workspace_context)]
AuthenticatedCtx = Annotated[WorkspaceContext, Depends(require_user)]
EditorCtx = Annotated[WorkspaceContext, Depends(require_editor)]
AdminCtx = Annotated[WorkspaceContext, Depends(require_admin)]
