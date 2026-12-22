"""Token usage ledger endpoint (/api/usage)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import User
from app.schemas.campaign import UsageSummaryResponse
from app.services.usage_service import get_usage_summary

router = APIRouter(tags=["Usage"])


@router.get("/usage", response_model=UsageSummaryResponse)
def usage_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_usage_summary(db, current_user.id)
