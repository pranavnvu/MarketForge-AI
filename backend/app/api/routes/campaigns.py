"""Campaign CRUD, CrewAI execution, SSE streaming, tasks, files, SEO, chat, and exports."""

import asyncio
import io
import json
import re
import zipfile
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import enforce_rate_limit, get_current_user, get_current_user_sse
from app.core.config import settings
from app.core.database import get_db
from app.models.entities import Campaign, ChatMessage, SEOReport, Task, User
from app.schemas.campaign import (
    CampaignCreateRequest,
    CampaignFileCreateRequest,
    CampaignFileResponse,
    CampaignResponse,
    CampaignStatusResponse,
    CampaignUpdateRequest,
    ChatExchangeResponse,
    ChatMessageCreateRequest,
    ChatMessageResponse,
    SEOReportResponse,
    TaskCreateRequest,
    TaskResponse,
    TaskUpdateRequest,
)
from app.services.billing_service import ensure_token_balance
from app.services.campaign_service import (
    create_campaign,
    get_user_campaign,
    get_user_task,
    list_user_campaigns,
    serialize_campaign,
    serialize_file,
    serialize_seo_report,
    update_campaign,
    upsert_campaign_file,
)
from app.services.chat_service import handle_workspace_chat
from app.services.execution_service import broker, trigger_campaign_generation
from app.services.pdf_service import generate_campaign_pdf

router = APIRouter(tags=["Campaigns"])


def _slugify(value: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", value.strip().lower()).strip("-") or "campaign"


@router.post("/campaigns", response_model=CampaignResponse, status_code=status.HTTP_201_CREATED)
def create_campaign_endpoint(
    payload: CampaignCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = create_campaign(db, current_user.id, payload)
    if payload.auto_generate:
        ensure_token_balance(db, current_user)
        if not settings.is_llm_configured:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Campaign saved, but no LLM provider is configured. Add credentials to backend/.env first.",
            )
        trigger_campaign_generation(campaign.id, current_user.id)
        campaign.campaign_status = "queued"
        db.commit()
        db.refresh(campaign)
    return serialize_campaign(campaign)


@router.get("/campaigns", response_model=list[CampaignResponse])
def list_campaigns_endpoint(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return [serialize_campaign(c) for c in list_user_campaigns(db, current_user.id)]


@router.get("/campaigns/{campaign_id}", response_model=CampaignResponse)
def get_campaign_endpoint(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    return serialize_campaign(campaign)


@router.put("/campaigns/{campaign_id}", response_model=CampaignResponse)
def update_campaign_endpoint(
    campaign_id: int,
    payload: CampaignUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    updated = update_campaign(db, campaign, payload)
    return serialize_campaign(updated)


@router.delete("/campaigns/{campaign_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_campaign_endpoint(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    if broker.is_running(campaign.id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a campaign while agents are actively running.",
        )
    db.delete(campaign)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/campaigns/{campaign_id}/generate",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(enforce_rate_limit)],
)
def generate_campaign_endpoint(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    ensure_token_balance(db, current_user)
    if not settings.is_llm_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "No LLM provider is configured. Start Ollama or set OPENAI_API_KEY / "
                "GEMINI_API_KEY in backend/.env."
            ),
        )

    started = trigger_campaign_generation(campaign.id, current_user.id)
    if not started:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Campaign generation is already in progress.",
        )

    campaign.campaign_status = "queued"
    campaign.error_message = None
    db.commit()
    return {
        "campaign_id": campaign.id,
        "status": "queued",
        "message": "CrewAI multi-agent workflow queued in background.",
    }


@router.get("/campaigns/{campaign_id}/status", response_model=CampaignStatusResponse)
def campaign_status_endpoint(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    latest_report = campaign.seo_reports[0] if campaign.seo_reports else None
    return CampaignStatusResponse(
        campaign_id=campaign.id,
        campaign_status=campaign.campaign_status,
        revision_count=campaign.revision_count,
        error_message=campaign.error_message,
        tasks=[TaskResponse.model_validate(t) for t in campaign.tasks],
        latest_seo_score=latest_report.seo_score if latest_report else None,
        updated_at=campaign.updated_at,
    )


@router.get("/campaigns/{campaign_id}/stream")
async def stream_campaign_events(
    campaign_id: int,
    request: Request,
    current_user: User = Depends(get_current_user_sse),
    db: Session = Depends(get_db),
):
    """Server-Sent Events endpoint streaming live CrewAI workflow events."""
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    loop = asyncio.get_running_loop()
    queue = broker.subscribe(campaign.id, loop)

    async def event_generator():
        try:
            init_payload = {
                "event": "connected",
                "campaign_id": campaign.id,
                "data": {"status": campaign.campaign_status},
            }
            yield f"data: {json.dumps(init_payload)}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    message = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(message)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            broker.unsubscribe(campaign.id, queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/campaigns/{campaign_id}/tasks", response_model=list[TaskResponse])
def list_campaign_tasks(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    return [TaskResponse.model_validate(t) for t in campaign.tasks]


@router.post(
    "/campaigns/{campaign_id}/tasks",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_campaign_task(
    campaign_id: int,
    payload: TaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    task = Task(
        campaign_id=campaign.id,
        agent_name=payload.agent_name.strip(),
        task_description=payload.task_description.strip(),
        task_status=payload.task_status,
        completed_at=datetime.now(timezone.utc) if payload.task_status == "completed" else None,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return TaskResponse.model_validate(task)


@router.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    payload: TaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    task = get_user_task(db, task_id, current_user.id)
    if payload.task_description is not None:
        task.task_description = payload.task_description.strip()
    if payload.task_status is not None:
        task.task_status = payload.task_status
        task.completed_at = (
            datetime.now(timezone.utc) if payload.task_status == "completed" else None
        )
    db.commit()
    db.refresh(task)
    return TaskResponse.model_validate(task)


@router.get("/campaigns/{campaign_id}/files", response_model=list[CampaignFileResponse])
def list_campaign_files(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    return [serialize_file(f, campaign.campaign_name) for f in campaign.files]


@router.post(
    "/campaigns/{campaign_id}/files",
    response_model=CampaignFileResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_campaign_file(
    campaign_id: int,
    payload: CampaignFileCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    saved = upsert_campaign_file(
        db=db,
        campaign_id=campaign.id,
        filename=payload.filename,
        content=payload.file_content,
        file_type=payload.file_type,
    )
    return serialize_file(saved, campaign.campaign_name)


@router.get("/campaigns/{campaign_id}/seo-report")
def get_campaign_seo_report(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    reports = [serialize_seo_report(r, campaign.campaign_name) for r in campaign.seo_reports]
    return {
        "campaign_id": campaign.id,
        "latest": reports[0] if reports else None,
        "history": list(reversed(reports)),
    }


@router.get("/seo-reports", response_model=list[SEOReportResponse])
def list_all_seo_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(SEOReport, Campaign.campaign_name)
        .join(Campaign, SEOReport.campaign_id == Campaign.id)
        .where(Campaign.user_id == current_user.id)
        .order_by(SEOReport.created_at.desc())
    ).all()
    return [serialize_seo_report(report, name) for report, name in rows]


@router.get("/campaigns/{campaign_id}/chat", response_model=list[ChatMessageResponse])
def get_campaign_chat(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    return [ChatMessageResponse.model_validate(m) for m in campaign.chat_messages]


@router.post(
    "/campaigns/{campaign_id}/chat",
    response_model=ChatExchangeResponse,
    dependencies=[Depends(enforce_rate_limit)],
)
def post_campaign_chat(
    campaign_id: int,
    payload: ChatMessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    ensure_token_balance(db, current_user)
    user_msg, assistant_msg, updated_files = handle_workspace_chat(
        db=db,
        user_id=current_user.id,
        campaign=campaign,
        user_text=payload.message,
    )
    return ChatExchangeResponse(
        user_message=ChatMessageResponse.model_validate(user_msg),
        assistant_message=ChatMessageResponse.model_validate(assistant_msg),
        updated_files=[serialize_file(f, campaign.campaign_name) for f in updated_files],
    )


@router.get("/campaigns/{campaign_id}/export/pdf")
def export_campaign_pdf(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    pdf_bytes = generate_campaign_pdf(campaign)
    filename = f"{_slugify(campaign.campaign_name)}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/campaigns/{campaign_id}/export/zip")
def export_campaign_zip(
    campaign_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    campaign = get_user_campaign(db, campaign_id, current_user.id)
    buffer = io.BytesIO()
    folder = _slugify(campaign.campaign_name)
    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_obj in campaign.files:
            zf.writestr(f"{folder}/{file_obj.filename}", file_obj.file_content)
    buffer.seek(0)
    return Response(
        content=buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{folder}.zip"'},
    )
