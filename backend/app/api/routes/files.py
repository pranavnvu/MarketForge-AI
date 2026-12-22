"""Markdown file registry endpoints (/api/files/*)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.entities import Campaign, CampaignFile, User
from app.schemas.campaign import CampaignFileResponse, CampaignFileUpdateRequest
from app.services.campaign_service import _safe_filename, get_user_file, serialize_file

router = APIRouter(prefix="/files", tags=["Files"])


@router.get("", response_model=list[CampaignFileResponse])
def list_all_user_files(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all campaign Markdown files owned by the authenticated user."""
    rows = db.execute(
        select(CampaignFile, Campaign.campaign_name)
        .join(Campaign, CampaignFile.campaign_id == Campaign.id)
        .where(Campaign.user_id == current_user.id)
        .order_by(CampaignFile.updated_at.desc())
    ).all()
    return [serialize_file(file_obj, campaign_name) for file_obj, campaign_name in rows]


@router.get("/{file_id}", response_model=CampaignFileResponse)
def get_file(
    file_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_obj = get_user_file(db, file_id, current_user.id)
    return serialize_file(file_obj)


@router.put("/{file_id}", response_model=CampaignFileResponse)
def update_file(
    file_id: int,
    payload: CampaignFileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_obj = get_user_file(db, file_id, current_user.id)
    if payload.filename is not None:
        file_obj.filename = _safe_filename(payload.filename)
    file_obj.file_content = payload.file_content
    file_obj.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(file_obj)
    return serialize_file(file_obj)


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(
    file_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file_obj = get_user_file(db, file_id, current_user.id)
    db.delete(file_obj)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
