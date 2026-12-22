"""Token allowance balance calculation and Stripe Checkout billing service."""

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.entities import BillingTransaction, UsageLedger, User

logger = get_logger(__name__)

# Usage-based token top-up packs sold via Stripe Checkout
TOKEN_PACKS: list[dict[str, Any]] = [
    {
        "id": "starter",
        "name": "Starter Pack",
        "description": "Enough for roughly 3–4 full multi-agent campaigns and revisions.",
        "input_tokens": 300_000,
        "output_tokens": 300_000,
        "amount_cents": 900,
        "currency": "usd",
        "unit_rate_label": "$0.015 / 1k tokens",
    },
    {
        "id": "growth",
        "name": "Growth Pack",
        "description": "For active teams running weekly campaigns and SEO iterations.",
        "input_tokens": 1_000_000,
        "output_tokens": 1_000_000,
        "amount_cents": 2400,
        "currency": "usd",
        "unit_rate_label": "$0.012 / 1k tokens",
        "recommended": True,
    },
    {
        "id": "pro",
        "name": "Studio Pack",
        "description": "High-volume token reserve for agencies and multi-brand desks.",
        "input_tokens": 3_000_000,
        "output_tokens": 3_000_000,
        "amount_cents": 5900,
        "currency": "usd",
        "unit_rate_label": "$0.010 / 1k tokens",
    },
]

TOKEN_PACKS_BY_ID: dict[str, dict[str, Any]] = {p["id"]: p for p in TOKEN_PACKS}


def get_token_balance(db: Session, user: User) -> dict[str, Any]:
    """Compute real token consumption and remaining free + purchased allowances."""
    used_input, used_output = db.execute(
        select(
            func.coalesce(func.sum(UsageLedger.input_tokens), 0),
            func.coalesce(func.sum(UsageLedger.output_tokens), 0),
        ).where(UsageLedger.user_id == user.id)
    ).one()

    used_in = int(used_input or 0)
    used_out = int(used_output or 0)

    free_in_total = settings.FREE_INPUT_TOKENS
    free_out_total = settings.FREE_OUTPUT_TOKENS
    purchased_in_total = int(user.purchased_input_tokens or 0)
    purchased_out_total = int(user.purchased_output_tokens or 0)

    free_in_remaining = max(0, free_in_total - used_in)
    free_out_remaining = max(0, free_out_total - used_out)

    total_in_allowance = free_in_total + purchased_in_total
    total_out_allowance = free_out_total + purchased_out_total

    total_in_remaining = max(0, total_in_allowance - used_in)
    total_out_remaining = max(0, total_out_allowance - used_out)

    purchased_in_remaining = max(0, total_in_remaining - free_in_remaining)
    purchased_out_remaining = max(0, total_out_remaining - free_out_remaining)

    free_exhausted = free_in_remaining == 0 or free_out_remaining == 0
    can_generate = total_in_remaining > 0 and total_out_remaining > 0

    return {
        "free_input_tokens": free_in_total,
        "free_output_tokens": free_out_total,
        "purchased_input_tokens": purchased_in_total,
        "purchased_output_tokens": purchased_out_total,
        "used_input_tokens": used_in,
        "used_output_tokens": used_out,
        "free_input_remaining": free_in_remaining,
        "free_output_remaining": free_out_remaining,
        "purchased_input_remaining": purchased_in_remaining,
        "purchased_output_remaining": purchased_out_remaining,
        "total_input_remaining": total_in_remaining,
        "total_output_remaining": total_out_remaining,
        "free_tokens_exhausted": free_exhausted,
        "can_generate": can_generate,
    }


def ensure_token_balance(db: Session, user: User) -> None:
    """Block AI execution when both free and purchased token allowances are exhausted."""
    balance = get_token_balance(db, user)
    if not balance["can_generate"]:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=(
                "Your free token allowance is exhausted. "
                "Purchase more tokens in Usage & Billing to continue generating campaigns."
            ),
        )


def list_user_transactions(db: Session, user_id: int) -> list[BillingTransaction]:
    return list(
        db.scalars(
            select(BillingTransaction)
            .where(BillingTransaction.user_id == user_id)
            .order_by(BillingTransaction.created_at.desc())
        ).all()
    )


def _credit_transaction_idempotent(
    db: Session, tx: BillingTransaction, payment_intent: str | None = None
) -> BillingTransaction:
    """Mark a BillingTransaction paid and credit user's token reserve exactly once."""
    if tx.status == "paid":
        return tx

    user = db.get(User, tx.user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User associated with this transaction was not found.",
        )

    user.purchased_input_tokens = int(user.purchased_input_tokens or 0) + tx.input_tokens
    user.purchased_output_tokens = int(user.purchased_output_tokens or 0) + tx.output_tokens
    tx.status = "paid"
    tx.stripe_payment_intent = payment_intent or tx.stripe_payment_intent
    tx.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(tx)
    logger.info(
        "Credited user %d with +%d input / +%d output tokens (session=%s).",
        user.id,
        tx.input_tokens,
        tx.output_tokens,
        tx.stripe_session_id,
    )
    return tx


def create_checkout_session(db: Session, user: User, pack_id: str) -> dict[str, Any]:
    """Create a real Stripe Checkout Session for a token top-up pack."""
    if not settings.is_stripe_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stripe is not configured on the backend. Add STRIPE_SECRET_KEY to backend/.env.",
        )

    pack = TOKEN_PACKS_BY_ID.get(pack_id)
    if pack is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unknown token pack '{pack_id}'.",
        )

    import stripe

    stripe.api_key = settings.STRIPE_SECRET_KEY
    frontend_url = settings.FRONTEND_URL.rstrip("/")

    try:
        session = stripe.checkout.Session.create(
            mode="payment",
            customer_email=user.email,
            line_items=[
                {
                    "price_data": {
                        "currency": pack["currency"],
                        "unit_amount": pack["amount_cents"],
                        "product_data": {
                            "name": f"MarketForge — {pack['name']}",
                            "description": (
                                f"{pack['input_tokens']:,} input tokens + "
                                f"{pack['output_tokens']:,} output tokens"
                            ),
                        },
                    },
                    "quantity": 1,
                }
            ],
            metadata={
                "user_id": str(user.id),
                "pack_id": pack["id"],
                "input_tokens": str(pack["input_tokens"]),
                "output_tokens": str(pack["output_tokens"]),
            },
            success_url=f"{frontend_url}/usage?billing=success&session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{frontend_url}/usage?billing=canceled",
        )
    except Exception as exc:
        logger.exception("Stripe Checkout session creation failed: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Stripe checkout error: {exc}",
        )

    tx = BillingTransaction(
        user_id=user.id,
        pack_id=pack["id"],
        pack_name=pack["name"],
        input_tokens=pack["input_tokens"],
        output_tokens=pack["output_tokens"],
        amount_cents=pack["amount_cents"],
        currency=pack["currency"],
        stripe_session_id=session.id,
        status="pending",
    )
    db.add(tx)
    db.commit()

    return {"checkout_url": session.url, "session_id": session.id}


def verify_checkout_session(db: Session, user: User, session_id: str) -> BillingTransaction:
    """Verify a Stripe Checkout Session server-side and credit tokens if paid."""
    if not settings.is_stripe_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stripe is not configured on the backend.",
        )

    tx = db.scalar(
        select(BillingTransaction).where(
            BillingTransaction.stripe_session_id == session_id,
            BillingTransaction.user_id == user.id,
        )
    )
    if tx is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Billing session not found for this account.",
        )

    if tx.status == "paid":
        return tx

    import stripe

    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        session = stripe.checkout.Session.retrieve(session_id)
    except Exception as exc:
        logger.exception("Failed to retrieve Stripe session %s: %s", session_id, exc)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Could not verify payment with Stripe: {exc}",
        )

    if getattr(session, "payment_status", None) == "paid":
        payment_intent = getattr(session, "payment_intent", None)
        return _credit_transaction_idempotent(
            db,
            tx,
            payment_intent=str(payment_intent) if payment_intent else None,
        )

    if getattr(session, "status", None) == "expired":
        tx.status = "failed"
        db.commit()
        db.refresh(tx)

    return tx


def handle_stripe_webhook(db: Session, payload: bytes, sig_header: str | None) -> dict[str, str]:
    """Process Stripe webhook events securely when STRIPE_WEBHOOK_SECRET is configured."""
    if not settings.is_stripe_configured or not settings.STRIPE_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Stripe webhook secret is not configured.",
        )

    import stripe

    stripe.api_key = settings.STRIPE_SECRET_KEY
    try:
        event = stripe.Webhook.construct_event(
            payload=payload,
            sig_header=sig_header,
            secret=settings.STRIPE_WEBHOOK_SECRET,
        )
    except Exception as exc:
        logger.warning("Invalid Stripe webhook signature: %s", exc)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid signature.")

    event_type = event.get("type")
    if event_type == "checkout.session.completed":
        obj = event["data"]["object"]
        session_id = obj.get("id")
        if session_id and obj.get("payment_status") == "paid":
            tx = db.scalar(
                select(BillingTransaction).where(
                    BillingTransaction.stripe_session_id == session_id
                )
            )
            if tx is not None:
                _credit_transaction_idempotent(
                    db, tx, payment_intent=obj.get("payment_intent")
                )

    return {"status": "ok"}
