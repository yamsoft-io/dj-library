from fastapi import APIRouter, Depends, Request, status

from dj_library.adapters.inbound.http.dependencies import AuthenticatedCtx, UowFactory, get_container
from dj_library.adapters.inbound.http.schemas import BillingStatusResponse, CheckoutSessionResponse, CustomerPortalResponse
from dj_library.application.use_cases.billing import (
    CreateCheckoutSession,
    GetBillingStatus,
    HandleStripeWebhook,
)
from dj_library.application.use_cases.billing_extended import CreateCustomerPortalSession, StartProTrial
from dj_library.bootstrap.container import Container

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/status", response_model=BillingStatusResponse)
def billing_status(uow_factory: UowFactory):
    return BillingStatusResponse.model_validate(GetBillingStatus(uow_factory).execute())


@router.post("/checkout", response_model=CheckoutSessionResponse)
def create_checkout(
    context: AuthenticatedCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    with container.uow_factory.with_workspace(context.workspace_id)() as uow:
        user = uow.users.get(context.user_id or 0)
    email = user.email if user else "user@example.com"
    result = CreateCheckoutSession(
        uow_factory,
        stripe_secret_key=container.settings.stripe_secret_key,
        price_id=container.settings.stripe_price_id_pro,
        success_url=f"{container.settings.app_public_url}/billing?billing=success",
        cancel_url=f"{container.settings.app_public_url}/billing?billing=cancel",
        trial_days=container.settings.stripe_trial_days,
    ).execute(user_email=email)
    return CheckoutSessionResponse(**result)


@router.post("/portal", response_model=CustomerPortalResponse)
def customer_portal(
    context: AuthenticatedCtx,
    uow_factory: UowFactory,
    container: Container = Depends(get_container),
):
    result = CreateCustomerPortalSession(
        uow_factory,
        stripe_secret_key=container.settings.stripe_secret_key,
        return_url=f"{container.settings.app_public_url}/billing",
    ).execute()
    return CustomerPortalResponse(**result)


@router.post("/trial")
def start_trial(uow_factory: UowFactory, container: Container = Depends(get_container)):
    return StartProTrial(uow_factory).execute(trial_days=container.settings.stripe_trial_days)


@router.post("/webhook", status_code=status.HTTP_204_NO_CONTENT)
async def stripe_webhook(request: Request, container: Container = Depends(get_container)):
    payload = await request.body()
    signature = request.headers.get("stripe-signature", "")
    HandleStripeWebhook(
        container.uow_factory,
        stripe_secret_key=container.settings.stripe_secret_key,
        webhook_secret=container.settings.stripe_webhook_secret,
    ).execute(payload, signature)
