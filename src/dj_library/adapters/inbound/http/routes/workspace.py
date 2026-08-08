from fastapi import APIRouter, Depends, status

from dj_library.adapters.inbound.http.dependencies import (
    AdminCtx,
    AuthenticatedCtx,
    UowFactory,
    get_container,
)
from dj_library.adapters.inbound.http.schemas import (
    AcceptInviteRequest,
    WorkspaceInviteCreateRequest,
    WorkspaceInviteResponse,
    WorkspaceMemberResponse,
    WorkspaceMemberRoleRequest,
    WorkspaceSwitchRequest,
    WorkspaceSummaryResponse,
    WorkspaceSwitchResponse,
)
from dj_library.application.use_cases.auth import issue_access_token
from dj_library.application.use_cases.workspace_members import (
    AcceptWorkspaceInvite,
    ChangeWorkspaceMemberRole,
    InviteWorkspaceMember,
    ListUserWorkspaces,
    ListWorkspaceInvites,
    ListWorkspaceMembers,
    RemoveWorkspaceMember,
    RevokeWorkspaceInvite,
    SwitchWorkspace,
)
from dj_library.bootstrap.container import Container

router = APIRouter(prefix="/workspace", tags=["workspace"])


@router.get("/list", response_model=list[WorkspaceSummaryResponse])
def list_workspaces(context: AuthenticatedCtx, uow_factory: UowFactory):
    return [
        WorkspaceSummaryResponse.model_validate(w)
        for w in ListUserWorkspaces(uow_factory).execute(context.user_id or 0)
    ]


@router.post("/switch", response_model=WorkspaceSwitchResponse)
def switch_workspace(
    request: WorkspaceSwitchRequest,
    context: AuthenticatedCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    result = SwitchWorkspace(uow_factory).execute(
        context.user_id or 0, request.workspace_id
    )
    token = issue_access_token(
        uow_factory,
        user_id=context.user_id or 0,
        workspace_id=result["workspace_id"],
        secret=container.settings.jwt_secret,
        algorithm=container.settings.jwt_algorithm,
        expire_minutes=container.settings.jwt_expire_minutes,
    )
    return WorkspaceSwitchResponse(
        access_token=token,
        workspace_id=result["workspace_id"],
        workspace_name=result["workspace_name"],
        role=result["role"],
    )


@router.get("/members", response_model=list[WorkspaceMemberResponse])
def list_members(context: AuthenticatedCtx, uow_factory: UowFactory):
    return [
        WorkspaceMemberResponse.model_validate(m)
        for m in ListWorkspaceMembers(uow_factory).execute()
    ]


@router.post("/invites", response_model=WorkspaceInviteResponse, status_code=status.HTTP_201_CREATED)
def create_invite(
    request: WorkspaceInviteCreateRequest,
    context: AdminCtx,
    uow_factory: UowFactory,
):
    return WorkspaceInviteResponse.model_validate(
        InviteWorkspaceMember(uow_factory).execute(request.email, request.role)
    )


@router.get("/invites", response_model=list[WorkspaceInviteResponse])
def list_invites(context: AuthenticatedCtx, uow_factory: UowFactory):
    return [
        WorkspaceInviteResponse(
            id=i["id"],
            email=i["email"],
            role=i["role"],
            expires_at=i["expires_at"],
            created_at=i["created_at"],
        )
        for i in ListWorkspaceInvites(uow_factory).execute()
    ]


@router.delete("/invites/{invite_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invite(invite_id: int, context: AdminCtx, uow_factory: UowFactory):
    RevokeWorkspaceInvite(uow_factory).execute(invite_id)


@router.post("/invites/accept")
def accept_invite(
    request: AcceptInviteRequest,
    context: AuthenticatedCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    result = AcceptWorkspaceInvite(uow_factory).execute(
        context.user_id or 0, request.token
    )
    switch = SwitchWorkspace(uow_factory).execute(
        context.user_id or 0, result["workspace_id"]
    )
    token = issue_access_token(
        uow_factory,
        user_id=context.user_id or 0,
        workspace_id=result["workspace_id"],
        secret=container.settings.jwt_secret,
        algorithm=container.settings.jwt_algorithm,
        expire_minutes=container.settings.jwt_expire_minutes,
    )
    return {
        "access_token": token,
        "workspace_id": switch["workspace_id"],
        "workspace_name": switch["workspace_name"],
        "role": switch["role"],
    }


@router.delete("/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(user_id: int, context: AdminCtx, uow_factory: UowFactory):
    RemoveWorkspaceMember(uow_factory).execute(context.user_id or 0, user_id)


@router.patch("/members/{user_id}", response_model=WorkspaceMemberResponse)
def change_member_role(
    user_id: int,
    request: WorkspaceMemberRoleRequest,
    context: AdminCtx,
    uow_factory: UowFactory,
):
    return WorkspaceMemberResponse.model_validate(
        ChangeWorkspaceMemberRole(uow_factory).execute(
            context.user_id or 0, user_id, request.role
        )
    )
