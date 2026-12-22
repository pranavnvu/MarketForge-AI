"""Health check and non-secret LLM provider metadata endpoints."""

from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.llm import get_llm_status
from app.models.entities import User

router = APIRouter(tags=["System"])


@router.get("/health")
def health_check():
    """Service health and configuration readiness endpoint."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.active_model,
        "llm_configured": settings.is_llm_configured,
    }


@router.get("/settings/llm")
def llm_settings(_current_user: User = Depends(get_current_user)):
    """Return non-secret LLM provider status for authenticated users."""
    return get_llm_status()
