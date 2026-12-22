"""Usage ledger recording and summary aggregation service."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.entities import Campaign, UsageLedger, User
from app.services.billing_service import (
    TOKEN_PACKS,
    get_token_balance,
    list_user_transactions,
)


def record_usage(
    db: Session,
    user_id: int,
    campaign_id: int | None,
    provider: str,
    model: str,
    input_tokens: int | None = None,
    output_tokens: int | None = None,
    estimated_cost: float | None = None,
) -> UsageLedger:
    """Persist a single LLM execution usage record (leaves missing values as NULL)."""
    entry = UsageLedger(
        user_id=user_id,
        campaign_id=campaign_id,
        provider=provider,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_cost=estimated_cost,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def get_usage_summary(db: Session, user_id: int) -> dict[str, Any]:
    """Aggregate real UsageLedger entries, token balance, packs, and purchase history."""
    rows = db.execute(
        select(UsageLedger, Campaign.campaign_name)
        .outerjoin(Campaign, UsageLedger.campaign_id == Campaign.id)
        .where(UsageLedger.user_id == user_id)
        .order_by(UsageLedger.created_at.desc())
    ).all()

    total_input = 0
    total_output = 0
    known_costs: list[float] = []
    unreported_cost_runs = 0
    unreported_token_runs = 0
    by_provider_map: dict[str, dict[str, Any]] = {}
    entries: list[dict[str, Any]] = []

    for entry, campaign_name in rows:
        if entry.input_tokens is None and entry.output_tokens is None:
            unreported_token_runs += 1
        else:
            total_input += entry.input_tokens or 0
            total_output += entry.output_tokens or 0

        if entry.estimated_cost is None:
            unreported_cost_runs += 1
        else:
            known_costs.append(entry.estimated_cost)

        bucket = by_provider_map.setdefault(
            entry.provider,
            {
                "provider": entry.provider,
                "executions": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "estimated_cost": 0.0,
                "has_cost_data": False,
            },
        )
        bucket["executions"] += 1
        bucket["input_tokens"] += entry.input_tokens or 0
        bucket["output_tokens"] += entry.output_tokens or 0
        if entry.estimated_cost is not None:
            bucket["estimated_cost"] = round(bucket["estimated_cost"] + entry.estimated_cost, 6)
            bucket["has_cost_data"] = True

        entries.append(
            {
                "id": entry.id,
                "user_id": entry.user_id,
                "campaign_id": entry.campaign_id,
                "campaign_name": campaign_name,
                "provider": entry.provider,
                "model": entry.model,
                "input_tokens": entry.input_tokens,
                "output_tokens": entry.output_tokens,
                "estimated_cost": entry.estimated_cost,
                "created_at": entry.created_at,
            }
        )

    for bucket in by_provider_map.values():
        if not bucket["has_cost_data"]:
            bucket["estimated_cost"] = None

    user = db.get(User, user_id)
    balance = get_token_balance(db, user) if user else None
    transactions = list_user_transactions(db, user_id)

    return {
        "total_executions": len(rows),
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "total_estimated_cost": round(sum(known_costs), 6) if known_costs else None,
        "unreported_cost_runs": unreported_cost_runs,
        "unreported_token_runs": unreported_token_runs,
        "by_provider": list(by_provider_map.values()),
        "entries": entries,
        "balance": balance,
        "packs": TOKEN_PACKS,
        "transactions": transactions,
        "stripe_configured": settings.is_stripe_configured,
    }
