"""Campaign CRUD, Kanban task management, Markdown file registry, and SEO serialization."""

import json
import re
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import Campaign, CampaignFile, SEOReport, Task
from app.schemas.campaign import CampaignCreateRequest, CampaignUpdateRequest


def _safe_filename(name: str) -> str:
    """Sanitize a filename to prevent path traversal and ensure clean Markdown naming."""
    cleaned = re.sub(r"[^a-zA-Z0-9._\- ]", "", name).strip().replace(" ", "_")
    cleaned = cleaned.lstrip(".")
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Filename must contain valid alphanumeric characters.",
        )
    if not cleaned.lower().endswith((".md", ".txt")):
        cleaned = f"{cleaned}.md"
    return cleaned


def parse_json_safe(raw: str, fallback: Any) -> Any:
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return fallback


def serialize_campaign(campaign: Campaign) -> dict[str, Any]:
    latest_report = campaign.seo_reports[0] if campaign.seo_reports else None
    return {
        "id": campaign.id,
        "user_id": campaign.user_id,
        "campaign_name": campaign.campaign_name,
        "brand_name": campaign.brand_name,
        "campaign_brief": parse_json_safe(campaign.campaign_brief, {}),
        "campaign_status": campaign.campaign_status,
        "error_message": campaign.error_message,
        "revision_count": campaign.revision_count,
        "latest_seo_score": latest_report.seo_score if latest_report else None,
        "file_count": len(campaign.files),
        "task_count": len(campaign.tasks),
        "created_at": campaign.created_at,
        "updated_at": campaign.updated_at,
    }


def serialize_file(file: CampaignFile, campaign_name: str | None = None) -> dict[str, Any]:
    return {
        "id": file.id,
        "campaign_id": file.campaign_id,
        "campaign_name": campaign_name or (file.campaign.campaign_name if file.campaign else None),
        "filename": file.filename,
        "file_content": file.file_content,
        "file_type": file.file_type,
        "updated_at": file.updated_at,
    }


def serialize_seo_report(report: SEOReport, campaign_name: str | None = None) -> dict[str, Any]:
    coverage = parse_json_safe(report.keyword_coverage, {})
    if isinstance(coverage, dict) and coverage:
        covered = sum(1 for v in coverage.values() if isinstance(v, (int, float)) and v > 0)
        coverage_pct = round((covered / len(coverage)) * 100.0, 1)
    else:
        coverage_pct = 0.0

    return {
        "id": report.id,
        "campaign_id": report.campaign_id,
        "campaign_name": campaign_name or (report.campaign.campaign_name if report.campaign else None),
        "seo_score": report.seo_score,
        "keyword_coverage": coverage,
        "keyword_coverage_percent": coverage_pct,
        "readability_score": report.readability_score,
        "readability_assessment": report.readability_assessment,
        "audit_status": report.audit_status,
        "missing_keywords": parse_json_safe(report.missing_keywords, []),
        "issues": parse_json_safe(report.issues, []),
        "recommendations": parse_json_safe(report.recommendations, []),
        "score_basis": report.score_basis,
        "created_at": report.created_at,
    }


def create_campaign(db: Session, user_id: int, payload: CampaignCreateRequest) -> Campaign:
    """Create a campaign record and seed initial Kanban tasks for the three CrewAI agents."""
    brief_dict = payload.model_dump(exclude={"campaign_name", "auto_generate"})
    campaign_name = (
        payload.campaign_name.strip()
        if payload.campaign_name and payload.campaign_name.strip()
        else f"{payload.brand_name} — {payload.product_name}"
    )

    campaign = Campaign(
        user_id=user_id,
        campaign_name=campaign_name,
        brand_name=payload.brand_name.strip(),
        campaign_brief=json.dumps(brief_dict),
        campaign_status="draft",
    )
    db.add(campaign)
    db.flush()

    initial_tasks = [
        Task(
            campaign_id=campaign.id,
            agent_name="Marketing Strategist",
            task_description=(
                f"Analyze brief for {payload.brand_name} ({payload.product_name}) and build "
                "brand positioning, target segments, channel mix, messaging, and SEO keywords."
            ),
            task_status="todo",
        ),
        Task(
            campaign_id=campaign.id,
            agent_name="Marketing Copywriter",
            task_description=(
                "Write Instagram captions, Facebook ads, Google Ads sets, product description, "
                "and marketing emails aligned with the campaign strategy."
            ),
            task_status="todo",
        ),
        Task(
            campaign_id=campaign.id,
            agent_name="SEO Reviewer",
            task_description=(
                "Audit generated copy for keyword coverage, placement, readability, CTAs, "
                "and content quality; request controlled revisions if needed."
            ),
            task_status="todo",
        ),
    ]
    db.add_all(initial_tasks)
    db.commit()
    db.refresh(campaign)
    return campaign


def get_user_campaign(db: Session, campaign_id: int, user_id: int) -> Campaign:
    """Fetch a campaign ensuring ownership belongs to user_id."""
    campaign = db.scalar(
        select(Campaign).where(Campaign.id == campaign_id, Campaign.user_id == user_id)
    )
    if campaign is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found.",
        )
    return campaign


def list_user_campaigns(db: Session, user_id: int) -> list[Campaign]:
    return list(
        db.scalars(
            select(Campaign)
            .where(Campaign.user_id == user_id)
            .order_by(Campaign.updated_at.desc())
        ).all()
    )


def update_campaign(
    db: Session, campaign: Campaign, payload: CampaignUpdateRequest
) -> Campaign:
    if payload.campaign_name is not None:
        campaign.campaign_name = payload.campaign_name.strip()
    if payload.brand_name is not None:
        campaign.brand_name = payload.brand_name.strip()
    if payload.campaign_brief is not None:
        campaign.campaign_brief = json.dumps(payload.campaign_brief.model_dump())
    campaign.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(campaign)
    return campaign


def upsert_campaign_file(
    db: Session,
    campaign_id: int,
    filename: str,
    content: str,
    file_type: str = "markdown",
) -> CampaignFile:
    """Create or update a Markdown file inside a campaign's file registry."""
    safe_name = _safe_filename(filename)
    existing = db.scalar(
        select(CampaignFile).where(
            CampaignFile.campaign_id == campaign_id,
            CampaignFile.filename == safe_name,
        )
    )
    if existing is not None:
        existing.file_content = content
        existing.file_type = file_type
        existing.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(existing)
        return existing

    new_file = CampaignFile(
        campaign_id=campaign_id,
        filename=safe_name,
        file_content=content,
        file_type=file_type,
    )
    db.add(new_file)
    db.commit()
    db.refresh(new_file)
    return new_file


def get_user_file(db: Session, file_id: int, user_id: int) -> CampaignFile:
    """Fetch a CampaignFile verifying ownership via its parent Campaign."""
    file_obj = db.scalar(
        select(CampaignFile)
        .join(Campaign, CampaignFile.campaign_id == Campaign.id)
        .where(CampaignFile.id == file_id, Campaign.user_id == user_id)
    )
    if file_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found.",
        )
    return file_obj


def get_user_task(db: Session, task_id: int, user_id: int) -> Task:
    """Fetch a Task verifying ownership via its parent Campaign."""
    task_obj = db.scalar(
        select(Task)
        .join(Campaign, Task.campaign_id == Campaign.id)
        .where(Task.id == task_id, Campaign.user_id == user_id)
    )
    if task_obj is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found.",
        )
    return task_obj


def save_seo_report(db: Session, campaign_id: int, audit: dict[str, Any]) -> SEOReport:
    """Persist an SEO audit snapshot to SEOReports."""
    report = SEOReport(
        campaign_id=campaign_id,
        seo_score=float(audit.get("seo_score", 0.0)),
        keyword_coverage=json.dumps(audit.get("keyword_coverage", {})),
        readability_score=float(audit.get("readability_score", 0.0)),
        readability_assessment=str(audit.get("readability_assessment", "")),
        audit_status=str(audit.get("audit_status", "needs_revision")),
        missing_keywords=json.dumps(audit.get("missing_keywords", [])),
        issues=json.dumps(audit.get("issues", [])),
        recommendations=json.dumps(audit.get("recommendations", [])),
        score_basis=str(
            audit.get(
                "score_basis",
                "Internal content-quality heuristic (not live search engine ranking data).",
            )
        ),
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
