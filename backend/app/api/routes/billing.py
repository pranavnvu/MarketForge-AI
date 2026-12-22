"""Stripe billing and token allowance endpoints (/api/billing/*)."""

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.campaign import (
    BillingTransactionResponse,
    CheckoutRequest,
    CheckoutResponse,
    TokenBalanceResponse,
)
from app.services.billing_service import (
    create_checkout_session,
    get_token_balance,
    handle_stripe_webhook,
    verify_checkout_session,
)

router = APIRouter(prefix="/billing", tags=["Billing"])


@router.get("/balance", response_model=TokenBalanceResponse)
def billing_balance(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_token_balance(db, current_user)


@router.post("/checkout", response_model=CheckoutResponse)
def billing_checkout(
    payload: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_checkout_session(db, current_user, payload.pack_id)


@router.get("/verify", response_model=BillingTransactionResponse)
def billing_verify(
    session_id: str = Query(..., min_length=5),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = verify_checkout_session(db, current_user, session_id)
    return BillingTransactionResponse.model_validate(tx)


@router.post("/webhook")
async def billing_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="stripe-signature"),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    return handle_stripe_webhook(db, raw_body, stripe_signature)
