from fastapi import APIRouter, Depends, status

from dj_library.adapters.inbound.http.dependencies import AuthenticatedCtx, UowFactory, get_container
from dj_library.adapters.inbound.http.schemas import (
    OAuthLoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    ProfilePatchRequest,
    ProfileResponse,
    PublicProfileResponse,
    VerifyEmailRequest,
)
from dj_library.application.use_cases.auth_extended import (
    OAuthLoginOrRegister,
    RequestEmailVerification,
    RequestPasswordReset,
    ResetPassword,
    VerifyEmail,
)
from dj_library.application.use_cases.auth import issue_access_token
from dj_library.application.use_cases.profile import GetMyProfile, GetPublicProfile, UpdateMyProfile
from dj_library.bootstrap.container import Container

router = APIRouter(prefix="/profile", tags=["profile"])
auth_ext_router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=ProfileResponse)
def get_profile(context: AuthenticatedCtx, uow_factory: UowFactory):
    return ProfileResponse.model_validate(
        GetMyProfile(uow_factory).execute(context.user_id or 0)
    )


@router.patch("/me", response_model=ProfileResponse)
def patch_profile(
    request: ProfilePatchRequest,
    context: AuthenticatedCtx,
    uow_factory: UowFactory,
):
    fields = request.model_fields_set
    return ProfileResponse.model_validate(
        UpdateMyProfile(uow_factory).execute(
            context.user_id or 0,
            bio=request.bio if "bio" in fields else None,
            genres=request.genres if "genres" in fields else None,
            public_slug=request.public_slug if "public_slug" in fields else None,
            featured_playlist_ids=(
                request.featured_playlist_ids if "featured_playlist_ids" in fields else None
            ),
            display_name=request.display_name if "display_name" in fields else None,
        )
    )


public_router = APIRouter(prefix="/dj", tags=["public"])


@public_router.get("/{slug}", response_model=PublicProfileResponse)
def public_profile(slug: str, uow_factory: UowFactory):
    return PublicProfileResponse.model_validate(GetPublicProfile(uow_factory).execute(slug))


@auth_ext_router.post("/verify-email/request")
def request_verify(context: AuthenticatedCtx, uow_factory: UowFactory):
    return RequestEmailVerification(uow_factory).execute(context.user_id or 0)


@auth_ext_router.post("/verify-email", status_code=status.HTTP_204_NO_CONTENT)
def verify_email(request: VerifyEmailRequest, uow_factory: UowFactory):
    VerifyEmail(uow_factory).execute(request.token)


@auth_ext_router.post("/password-reset/request")
def password_reset_request(request: PasswordResetRequest, uow_factory: UowFactory):
    return RequestPasswordReset(uow_factory).execute(request.email)


@auth_ext_router.post("/password-reset/confirm", status_code=status.HTTP_204_NO_CONTENT)
def password_reset_confirm(
    request: PasswordResetConfirmRequest,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    ResetPassword(uow_factory, container.settings.auth_password_salt).execute(
        request.token, request.new_password
    )


@auth_ext_router.post("/oauth")
def oauth_login(
    request: OAuthLoginRequest,
    container: Container = Depends(get_container),
):
    result = OAuthLoginOrRegister(
        container.uow_factory,
        container.settings.auth_password_salt,
    ).execute(
        request.provider,
        request.oauth_id,
        request.email,
        request.workspace_name,
    )
    token = issue_access_token(
        container.uow_factory,
        user_id=result["user_id"],
        workspace_id=result["workspace_id"],
        secret=container.settings.jwt_secret,
        algorithm=container.settings.jwt_algorithm,
        expire_minutes=container.settings.jwt_expire_minutes,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": result["user_id"],
        "workspace_id": result["workspace_id"],
        "email": result["email"],
        "role": result["role"],
    }
