from contextlib import contextmanager

from sqlalchemy.orm import sessionmaker

from .repositories import (
    SqlAlchemyCrateRepository,
    SqlAlchemyImportJobRepository,
    SqlAlchemyNotificationRepository,
    SqlAlchemyPlaylistRepository,
    SqlAlchemySourceRepository,
    SqlAlchemyTrackRepository,
    SqlAlchemyUserRepository,
    SqlAlchemyTier2Repository,
    SqlAlchemyWorkspaceInviteRepository,
    SqlAlchemyWorkspaceMemberRepository,
    SqlAlchemyWorkspaceRepository,
)


class SqlAlchemyUnitOfWork:
    def __init__(
        self,
        session_factory: sessionmaker,
        workspace_id: int = 1,
        user_id: int | None = None,
        enforce_plan_limits: bool = False,
    ):
        self._session_factory = session_factory
        self._workspace_id = workspace_id
        self._user_id = user_id
        self._session = None
        self.workspace_id = workspace_id
        self.user_id = user_id
        self.enforce_plan_limits = enforce_plan_limits

    def __enter__(self):
        self._session = self._session_factory()
        self.tracks = SqlAlchemyTrackRepository(
            self._session, self._workspace_id, self._user_id
        )
        self.sources = SqlAlchemySourceRepository(self._session, self._workspace_id)
        self.jobs = SqlAlchemyImportJobRepository(self._session, self._workspace_id)
        self.playlists = SqlAlchemyPlaylistRepository(self._session, self._workspace_id)
        self.crates = SqlAlchemyCrateRepository(self._session, self._workspace_id)
        self.workspaces = SqlAlchemyWorkspaceRepository(self._session)
        self.users = SqlAlchemyUserRepository(self._session)
        self.notifications = SqlAlchemyNotificationRepository(self._session, self._workspace_id)
        self.workspace_members = SqlAlchemyWorkspaceMemberRepository(self._session)
        self.workspace_invites = SqlAlchemyWorkspaceInviteRepository(self._session)
        self.tier2 = SqlAlchemyTier2Repository(self._session, self._workspace_id)
        return self

    def __exit__(self, exc_type, exc, traceback):
        if exc_type:
            self.rollback()
        if self._session is not None:
            self._session.close()

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    @property
    def session(self):
        return self._session

    @contextmanager
    def savepoint(self):
        with self._session.begin_nested():
            yield


class SqlAlchemyUnitOfWorkFactory:
    def __init__(
        self,
        session_factory: sessionmaker,
        workspace_id: int = 1,
        user_id: int | None = None,
        enforce_plan_limits: bool = False,
    ):
        self._session_factory = session_factory
        self._workspace_id = workspace_id
        self._user_id = user_id
        self._enforce_plan_limits = enforce_plan_limits

    def with_workspace(self, workspace_id: int) -> "SqlAlchemyUnitOfWorkFactory":
        return SqlAlchemyUnitOfWorkFactory(
            self._session_factory,
            workspace_id,
            self._user_id,
            self._enforce_plan_limits,
        )

    def with_user(self, user_id: int) -> "SqlAlchemyUnitOfWorkFactory":
        return SqlAlchemyUnitOfWorkFactory(
            self._session_factory,
            self._workspace_id,
            user_id,
            self._enforce_plan_limits,
        )

    def __call__(self) -> SqlAlchemyUnitOfWork:
        return SqlAlchemyUnitOfWork(
            self._session_factory,
            self._workspace_id,
            self._user_id,
            self._enforce_plan_limits,
        )
