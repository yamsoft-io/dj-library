from __future__ import annotations

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.domain.exceptions import ValidationError


class CreateCustomerPortalSession:
    def __init__(
        self,
        uow_factory: UnitOfWorkFactoryPort,
        *,
        stripe_secret_key: str,
        return_url: str,
    ):
        self._uow_factory = uow_factory
        self._stripe_secret_key = stripe_secret_key
        self._return_url = return_url

    def execute(self) -> dict:
        if not self._stripe_secret_key:
            raise ValidationError("Stripe billing is not configured")
        import stripe

        stripe.api_key = self._stripe_secret_key
        with self._uow_factory() as uow:
            workspace = uow.workspaces.get(uow.workspace_id)
            if not workspace or not workspace.stripe_customer_id:
                raise ValidationError("No billing account found")
            session = stripe.billing_portal.Session.create(
                customer=workspace.stripe_customer_id,
                return_url=self._return_url,
            )
            return {"portal_url": session.url}


class StartProTrial:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self, trial_days: int = 14) -> dict:
        from datetime import timedelta

        from dj_library.domain.entities import utc_now

        with self._uow_factory() as uow:
            workspace = uow.workspaces.get(uow.workspace_id)
            if not workspace:
                raise ValidationError("Workspace not found")
            if workspace.subscription_tier == "pro":
                return {"subscription_tier": "pro", "already_pro": True}
            workspace.subscription_tier = "pro"
            uow.workspaces.save(workspace)
            uow.commit()
            expires = utc_now() + timedelta(days=trial_days)
            return {
                "subscription_tier": "pro",
                "trial": True,
                "trial_expires_at": expires,
            }
