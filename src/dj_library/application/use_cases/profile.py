from __future__ import annotations

import re
import secrets

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.domain.exceptions import NotFoundError, ValidationError


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug[:48] or secrets.token_hex(4)


class GetMyProfile:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, user_id: int) -> dict:
        with self._uow_factory() as uow:
            user = uow.users.get(user_id)
            if not user:
                raise NotFoundError("User not found")
            return _profile_dict(user)


class UpdateMyProfile:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(
        self,
        user_id: int,
        *,
        bio: str | None = None,
        genres: list[str] | None = None,
        public_slug: str | None = None,
        display_name: str | None = None,
        featured_playlist_ids: list[int] | None = None,
    ) -> dict:
        with self._uow_factory() as uow:
            user = uow.users.get(user_id)
            if not user:
                raise NotFoundError("User not found")
            if bio is not None:
                user.bio = bio.strip() or None
            if display_name is not None:
                user.display_name = display_name.strip() or None
            if genres is not None:
                user.genres = genres
            if featured_playlist_ids is not None:
                user.featured_playlist_ids = featured_playlist_ids
            if public_slug is not None:
                slug = _slugify(public_slug) if public_slug else None
                if slug:
                    existing = uow.users.get_by_public_slug(slug)
                    if existing and existing.id != user.id:
                        raise ValidationError("Public slug already taken")
                user.public_slug = slug
            elif user.public_slug is None and user.email:
                user.public_slug = _slugify(user.email.split("@")[0])
            uow.users.save(user)
            uow.commit()
            return _profile_dict(user)


class GetPublicProfile:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, slug: str) -> dict:
        with self._uow_factory() as uow:
            user = uow.users.get_by_public_slug(slug)
            if not user or not user.public_slug:
                raise NotFoundError("Profile not found")
            featured = []
            for playlist_id in user.featured_playlist_ids:
                playlist = uow.playlists.get(playlist_id, user.workspace_id)
                if playlist and playlist.is_public:
                    featured.append(
                        {
                            "id": playlist.id,
                            "name": playlist.name,
                            "description": playlist.description,
                            "share_token": playlist.share_token,
                            "track_count": len(playlist.tracks),
                        }
                    )
            return {
                "slug": user.public_slug,
                "display_name": user.display_name or user.public_slug,
                "bio": user.bio,
                "genres": user.genres,
                "featured_sets": featured,
            }


def _profile_dict(user) -> dict:
    return {
        "user_id": user.id,
        "email": user.email,
        "public_slug": user.public_slug,
        "display_name": user.display_name,
        "bio": user.bio,
        "genres": user.genres,
        "featured_playlist_ids": user.featured_playlist_ids,
        "email_verified": user.email_verified,
    }
