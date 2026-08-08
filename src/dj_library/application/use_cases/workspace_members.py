from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.domain.entities import WorkspaceInvite, WorkspaceMember, utc_now
from dj_library.domain.exceptions import NotFoundError, ValidationError


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _ensure_membership(uow, user_id: int, workspace_id: int, role: str = "admin") -> WorkspaceMember:
    member = uow.workspace_members.get(workspace_id, user_id)
    if member:
        return member
    member = WorkspaceMember(workspace_id=workspace_id, user_id=user_id, role=role)
    uow.workspace_members.add(member)
    return member


class ListWorkspaceMembers:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> list[dict]:
        with self._uow_factory() as uow:
            members = uow.workspace_members.list(uow.workspace_id)
            result = []
            for member in members:
                user = uow.users.get(member.user_id)
                if user:
                    result.append(
                        {
                            "user_id": user.id,
                            "email": user.email,
                            "role": member.role,
                            "joined_at": member.joined_at,
                        }
                    )
            return result


class ListUserWorkspaces:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, user_id: int) -> list[dict]:
        with self._uow_factory() as uow:
            memberships = uow.workspace_members.list_for_user(user_id)
            result = []
            for membership in memberships:
                workspace = uow.workspaces.get(membership.workspace_id)
                if workspace:
                    result.append(
                        {
                            "workspace_id": workspace.id,
                            "workspace_name": workspace.name,
                            "role": membership.role,
                            "joined_at": membership.joined_at,
                        }
                    )
            return result


class SwitchWorkspace:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, user_id: int, workspace_id: int) -> dict:
        with self._uow_factory() as uow:
            member = uow.workspace_members.get(workspace_id, user_id)
            if not member:
                raise ValidationError("You are not a member of this workspace")
            workspace = uow.workspaces.get(workspace_id)
            if not workspace:
                raise NotFoundError("Workspace not found")
            return {
                "workspace_id": workspace_id,
                "workspace_name": workspace.name,
                "role": member.role,
            }


class InviteWorkspaceMember:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, email: str, role: str = "editor") -> dict:
        email = email.strip().lower()
        if not email or "@" not in email:
            raise ValidationError("Valid email required")
        if role not in ("admin", "editor", "viewer"):
            raise ValidationError("Invalid role")
        with self._uow_factory() as uow:
            invite = WorkspaceInvite(
                workspace_id=uow.workspace_id,
                email=email,
                role=role,
                token=secrets.token_urlsafe(32),
                expires_at=utc_now() + timedelta(days=7),
            )
            uow.workspace_invites.add(invite)
            uow.commit()
            return {
                "invite_token": invite.token,
                "email": invite.email,
                "role": invite.role,
                "expires_at": invite.expires_at,
            }


class AcceptWorkspaceInvite:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, user_id: int, token: str) -> dict:
        with self._uow_factory() as uow:
            invite = uow.workspace_invites.get_by_token(token)
            if not invite:
                raise NotFoundError("Invite not found")
            if _as_utc(invite.expires_at) < utc_now():
                raise ValidationError("Invite expired")
            user = uow.users.get(user_id)
            if not user:
                raise NotFoundError("User not found")
            if user.email.lower() != invite.email.lower():
                raise ValidationError("Invite email does not match your account")
            existing = uow.workspace_members.get(invite.workspace_id, user_id)
            if not existing:
                member = WorkspaceMember(
                    workspace_id=invite.workspace_id,
                    user_id=user_id,
                    role=invite.role,
                )
                uow.workspace_members.add(member)
            uow.workspace_invites.delete(invite.id or 0)
            uow.commit()
            return {"workspace_id": invite.workspace_id, "role": invite.role}


class ListWorkspaceInvites:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> list[dict]:
        with self._uow_factory() as uow:
            invites = uow.workspace_invites.list(uow.workspace_id)
            return [
                {
                    "id": i.id,
                    "email": i.email,
                    "role": i.role,
                    "expires_at": i.expires_at,
                    "created_at": i.created_at,
                }
                for i in invites
            ]


class RevokeWorkspaceInvite:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, invite_id: int) -> None:
        with self._uow_factory() as uow:
            invites = uow.workspace_invites.list(uow.workspace_id)
            if not any(i.id == invite_id for i in invites):
                raise NotFoundError("Invite not found")
            uow.workspace_invites.delete(invite_id)
            uow.commit()


class RemoveWorkspaceMember:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, actor_id: int, target_user_id: int) -> None:
        with self._uow_factory() as uow:
            if target_user_id == actor_id:
                raise ValidationError("Cannot remove yourself")
            admins = [
                m for m in uow.workspace_members.list(uow.workspace_id) if m.role == "admin"
            ]
            target = uow.workspace_members.get(uow.workspace_id, target_user_id)
            if not target:
                raise NotFoundError("Member not found")
            if target.role == "admin" and len(admins) <= 1:
                raise ValidationError("Cannot remove the only admin")
            if not uow.workspace_members.delete(uow.workspace_id, target_user_id):
                raise NotFoundError("Member not found")
            uow.commit()


class ChangeWorkspaceMemberRole:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, actor_id: int, target_user_id: int, role: str) -> dict:
        if role not in ("admin", "editor", "viewer"):
            raise ValidationError("Invalid role")
        with self._uow_factory() as uow:
            target = uow.workspace_members.get(uow.workspace_id, target_user_id)
            if not target:
                raise NotFoundError("Member not found")
            if target.role == "admin" and role != "admin":
                admins = [
                    m for m in uow.workspace_members.list(uow.workspace_id) if m.role == "admin"
                ]
                if len(admins) <= 1:
                    raise ValidationError("Cannot demote the only admin")
            updated = uow.workspace_members.update_role(
                uow.workspace_id, target_user_id, role
            )
            uow.commit()
            user = uow.users.get(target_user_id)
            return {
                "user_id": target_user_id,
                "email": user.email if user else "",
                "role": updated.role,
                "joined_at": updated.joined_at,
            }


class EnsureUserWorkspaceMembership:
    """Backfill membership for legacy users without workspace_members rows."""

    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, user_id: int, workspace_id: int) -> None:
        with self._uow_factory() as uow:
            _ensure_membership(uow, user_id, workspace_id, role="admin")
            uow.commit()
