from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.application.use_cases.auth import hash_password
from dj_library.domain.exceptions import NotFoundError, ValidationError


class RequestEmailVerification:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, user_id: int) -> dict:
        with self._uow_factory() as uow:
            user = uow.users.get(user_id)
            if not user:
                raise NotFoundError("User not found")
            token = secrets.token_urlsafe(32)
            user.verification_token = token
            uow.users.save(user)
            uow.commit()
            return {"verification_token": token, "email": user.email}


class VerifyEmail:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, token: str) -> None:
        with self._uow_factory() as uow:
            user = uow.users.get_by_verification_token(token)
            if not user:
                raise ValidationError("Invalid verification token")
            user.email_verified = True
            user.verification_token = None
            uow.users.save(user)
            uow.commit()


class RequestPasswordReset:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, email: str) -> dict:
        with self._uow_factory() as uow:
            user = uow.users.get_by_email(email.strip().lower())
            if not user:
                return {"sent": False}
            token = secrets.token_urlsafe(32)
            user.reset_token = token
            user.reset_token_expires = datetime.now(timezone.utc) + timedelta(hours=2)
            uow.users.save(user)
            uow.commit()
            return {"sent": True, "reset_token": token}


class ResetPassword:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort, password_salt: str):
        self._uow_factory = uow_factory
        self._password_salt = password_salt

    def execute(self, token: str, new_password: str) -> None:
        if len(new_password) < 8:
            raise ValidationError("Password must be at least 8 characters")
        with self._uow_factory() as uow:
            user = uow.users.get_by_reset_token(token)
            if not user or not user.reset_token_expires:
                raise ValidationError("Invalid reset token")
            if user.reset_token_expires < datetime.now(timezone.utc):
                raise ValidationError("Reset token expired")
            user.password_hash = hash_password(new_password, self._password_salt)
            user.reset_token = None
            user.reset_token_expires = None
            uow.users.save(user)
            uow.commit()


class OAuthLoginOrRegister:
    """Google OAuth stub — links or creates user by oauth provider id."""

    def __init__(self, uow_factory: UnitOfWorkFactoryPort, password_salt: str):
        self._uow_factory = uow_factory
        self._password_salt = password_salt

    def execute(
        self,
        provider: str,
        oauth_id: str,
        email: str,
        workspace_name: str | None = None,
    ) -> dict:
        from dj_library.domain.entities import User, Workspace, WorkspaceMember

        email = email.strip().lower()
        with self._uow_factory() as uow:
            user = uow.users.get_by_oauth(provider, oauth_id)
            if not user:
                user = uow.users.get_by_email(email)
            created_new = False
            if not user:
                created_new = True
                workspace = Workspace(name=workspace_name or email.split("@")[0])
                uow.workspaces.add(workspace)
                user = User(
                    email=email,
                    password_hash=hash_password(secrets.token_urlsafe(32), self._password_salt),
                    workspace_id=workspace.id or 1,
                    email_verified=True,
                    oauth_provider=provider,
                    oauth_id=oauth_id,
                )
                uow.users.add(user)
                uow.workspace_members.add(
                    WorkspaceMember(
                        workspace_id=workspace.id or 1,
                        user_id=user.id or 0,
                        role="admin",
                    )
                )
            else:
                user.oauth_provider = provider
                user.oauth_id = oauth_id
                user.email_verified = True
                uow.users.save(user)
                if not uow.workspace_members.get(user.workspace_id, user.id or 0):
                    uow.workspace_members.add(
                        WorkspaceMember(
                            workspace_id=user.workspace_id,
                            user_id=user.id or 0,
                            role="admin",
                        )
                    )
            uow.commit()
            member = uow.workspace_members.get(user.workspace_id, user.id or 0)
            role = member.role if member else "editor"
            return {
                "user_id": user.id,
                "workspace_id": user.workspace_id,
                "email": user.email,
                "role": role,
                "created_new": created_new,
            }
