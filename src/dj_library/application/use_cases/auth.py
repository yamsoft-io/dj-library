import hashlib
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.domain.entities import User, Workspace, WorkspaceMember
from dj_library.domain.exceptions import ValidationError

_BCRYPT_PREFIX = "$2b$"
VALID_ROLES = frozenset({"admin", "editor", "viewer"})
ROLE_RANK = {"viewer": 0, "editor": 1, "admin": 2}


def hash_password(password: str, salt: str) -> str:
    del salt  # legacy salt kept for API compatibility; bcrypt embeds its own salt
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
    return hashed.decode()


def verify_password(password: str, salt: str, password_hash: str) -> bool:
    if password_hash.startswith(_BCRYPT_PREFIX):
        try:
            return bcrypt.checkpw(password.encode(), password_hash.encode())
        except ValueError:
            return False
    return hashlib.sha256(f"{salt}:{password}".encode()).hexdigest() == password_hash


class RegisterUser:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort, password_salt: str):
        self._uow_factory = uow_factory
        self._password_salt = password_salt

    def execute(self, email: str, password: str, workspace_name: str | None = None) -> User:
        email = email.strip().lower()
        if not email or "@" not in email:
            raise ValidationError("Valid email is required")
        if len(password) < 8:
            raise ValidationError("Password must be at least 8 characters")
        with self._uow_factory() as uow:
            if uow.users.get_by_email(email):
                raise ValidationError("Email already registered")
            workspace = Workspace(
                name=workspace_name or email.split("@")[0],
                subscription_tier="pro",
            )
            uow.workspaces.add(workspace)
            user = User(
                email=email,
                password_hash=hash_password(password, self._password_salt),
                workspace_id=workspace.id or 1,
            )
            uow.users.add(user)
            uow.workspace_members.add(
                WorkspaceMember(
                    workspace_id=workspace.id or 1,
                    user_id=user.id or 0,
                    role="admin",
                )
            )
            uow.commit()
            return user


class AuthenticateUser:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort, password_salt: str):
        self._uow_factory = uow_factory
        self._password_salt = password_salt

    def execute(self, email: str, password: str) -> User:
        with self._uow_factory() as uow:
            user = uow.users.get_by_email(email.strip().lower())
            if not user or not verify_password(password, self._password_salt, user.password_hash):
                raise ValidationError("Invalid email or password")
            return user


def create_access_token(
    *,
    user_id: int,
    workspace_id: int,
    role: str,
    secret: str,
    algorithm: str,
    expire_minutes: int,
) -> str:
    if role not in VALID_ROLES:
        raise ValidationError(f"Invalid role: {role}")
    payload = {
        "sub": str(user_id),
        "workspace_id": workspace_id,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=expire_minutes),
    }
    return jwt.encode(payload, secret, algorithm=algorithm)


def decode_access_token(token: str, secret: str, algorithm: str) -> dict:
    return jwt.decode(token, secret, algorithms=[algorithm])


def resolve_workspace_role(
    uow_factory: UnitOfWorkFactoryPort,
    user_id: int,
    workspace_id: int,
) -> str:
    with uow_factory() as uow:
        member = uow.workspace_members.get(workspace_id, user_id)
        if not member:
            raise ValidationError("You are not a member of this workspace")
        return member.role


def issue_access_token(
    uow_factory: UnitOfWorkFactoryPort,
    user_id: int,
    workspace_id: int,
    secret: str,
    algorithm: str,
    expire_minutes: int,
) -> str:
    role = resolve_workspace_role(uow_factory, user_id, workspace_id)
    return create_access_token(
        user_id=user_id,
        workspace_id=workspace_id,
        role=role,
        secret=secret,
        algorithm=algorithm,
        expire_minutes=expire_minutes,
    )


def role_at_least(role: str | None, minimum: str) -> bool:
    if role is None:
        return False
    return ROLE_RANK.get(role, -1) >= ROLE_RANK.get(minimum, 0)
