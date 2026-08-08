from __future__ import annotations

from dj_library.application.ports.repositories import UnitOfWorkFactoryPort
from dj_library.domain.exceptions import ValidationError


class GetBillingStatus:
    def __init__(self, uow_factory: UnitOfWorkFactoryPort):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        from dj_library.application.services.plans import limits_for_tier

        with self._uow_factory() as uow:
            workspace = uow.workspaces.get(uow.workspace_id)
            if not workspace:
                raise ValidationError("Workspace not found")
            limits = limits_for_tier(workspace.subscription_tier)
            sources = len(uow.sources.list(uow.workspace_id))
            playlists = len(uow.playlists.list(uow.workspace_id))
            from dj_library.application.models import TrackQuery

            _, track_total = uow.tracks.list(TrackQuery(limit=1, offset=0))
            return {
                "subscription_tier": workspace.subscription_tier,
                "limits": {
                    "max_sources": limits.max_sources,
                    "max_tracks": limits.max_tracks,
                    "max_playlists": limits.max_playlists,
                    "export_enabled": limits.export_enabled,
                    "harmonic_discovery": limits.harmonic_discovery,
                },
                "usage": {
                    "sources": sources,
                    "tracks": track_total,
                    "playlists": playlists,
                },
            }


class CreateCheckoutSession:
    def __init__(
        self,
        uow_factory: UnitOfWorkFactoryPort,
        *,
        stripe_secret_key: str,
        price_id: str,
        success_url: str,
        cancel_url: str,
        trial_days: int = 0,
    ):
        self._uow_factory = uow_factory
        self._stripe_secret_key = stripe_secret_key
        self._price_id = price_id
        self._success_url = success_url
        self._cancel_url = cancel_url
        self._trial_days = trial_days

    def execute(self, *, user_email: str) -> dict:
        if not self._stripe_secret_key or not self._price_id:
            raise ValidationError("Stripe billing is not configured")
        import stripe

        stripe.api_key = self._stripe_secret_key
        with self._uow_factory() as uow:
            workspace = uow.workspaces.get(uow.workspace_id)
            if not workspace:
                raise ValidationError("Workspace not found")
            customer_id = workspace.stripe_customer_id
            if not customer_id:
                customer = stripe.Customer.create(email=user_email)
                customer_id = customer.id
                workspace.stripe_customer_id = customer_id
                uow.workspaces.save(workspace)
                uow.commit()
            session_params: dict = {
                "customer": customer_id,
                "mode": "subscription",
                "line_items": [{"price": self._price_id, "quantity": 1}],
                "success_url": self._success_url,
                "cancel_url": self._cancel_url,
                "metadata": {"workspace_id": str(workspace.id)},
            }
            if self._trial_days > 0:
                session_params["subscription_data"] = {
                    "trial_period_days": self._trial_days,
                }
            session = stripe.checkout.Session.create(**session_params)
            return {"checkout_url": session.url, "session_id": session.id}


class HandleStripeWebhook:
    def __init__(
        self,
        uow_factory: UnitOfWorkFactoryPort,
        *,
        stripe_secret_key: str,
        webhook_secret: str,
    ):
        self._uow_factory = uow_factory
        self._stripe_secret_key = stripe_secret_key
        self._webhook_secret = webhook_secret

    def execute(self, payload: bytes, signature: str) -> None:
        if not self._stripe_secret_key or not self._webhook_secret:
            raise ValidationError("Stripe webhook is not configured")
        import stripe

        stripe.api_key = self._stripe_secret_key
        event = stripe.Webhook.construct_event(payload, signature, self._webhook_secret)
        if event["type"] in ("checkout.session.completed", "customer.subscription.updated"):
            session = event["data"]["object"]
            workspace_id = int(session.get("metadata", {}).get("workspace_id", 0))
            if workspace_id:
                with self._uow_factory.with_workspace(workspace_id)() as uow:
                    workspace = uow.workspaces.get(workspace_id)
                    if workspace:
                        workspace.subscription_tier = "pro"
                        workspace.stripe_subscription_id = session.get("subscription")
                        uow.workspaces.save(workspace)
                        uow.commit()
        elif event["type"] in (
            "customer.subscription.deleted",
            "customer.subscription.paused",
        ):
            subscription = event["data"]["object"]
            customer_id = subscription.get("customer")
            with self._uow_factory() as uow:
                for workspace_id in uow.workspaces.list_ids():
                    with self._uow_factory.with_workspace(workspace_id)() as wuow:
                        workspace = wuow.workspaces.get(workspace_id)
                        if workspace and workspace.stripe_customer_id == customer_id:
                            workspace.subscription_tier = "free"
                            workspace.stripe_subscription_id = None
                            wuow.workspaces.save(workspace)
                            wuow.commit()
                            break
