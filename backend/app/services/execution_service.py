"""Background CrewAI execution runner and real-time Server-Sent Events (SSE) broker."""

import asyncio
import json
import os
import threading
from datetime import datetime, timezone
from typing import Any

# Prevent CrewAI interactive tracing prompts or telemetry calls in background threads
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.logging import get_logger
from app.models.entities import Campaign, ChatMessage, Task
from app.services.campaign_service import save_seo_report, upsert_campaign_file
from app.services.usage_service import record_usage

logger = get_logger(__name__)


class CampaignEventBroker:
    """Thread-safe pub/sub broker delivering real-time workflow events to SSE listeners."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[int, list[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = {}
        self._active_runs: set[int] = set()

    def try_acquire(self, campaign_id: int) -> bool:
        with self._lock:
            if campaign_id in self._active_runs:
                return False
            self._active_runs.add(campaign_id)
            return True

    def release(self, campaign_id: int) -> None:
        with self._lock:
            self._active_runs.discard(campaign_id)

    def is_running(self, campaign_id: int) -> bool:
        with self._lock:
            return campaign_id in self._active_runs

    def subscribe(self, campaign_id: int, loop: asyncio.AbstractEventLoop) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        with self._lock:
            self._subscribers.setdefault(campaign_id, []).append((loop, queue))
        return queue

    def unsubscribe(self, campaign_id: int, queue: asyncio.Queue) -> None:
        with self._lock:
            subs = self._subscribers.get(campaign_id, [])
            self._subscribers[campaign_id] = [(lp, q) for (lp, q) in subs if q is not queue]
            if not self._subscribers[campaign_id]:
                self._subscribers.pop(campaign_id, None)

    def publish(self, campaign_id: int, event_type: str, data: dict[str, Any]) -> None:
        payload = {
            "event": event_type,
            "campaign_id": campaign_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": data,
        }
        with self._lock:
            subs = list(self._subscribers.get(campaign_id, []))
        for loop, queue in subs:
            try:
                loop.call_soon_threadsafe(queue.put_nowait, payload)
            except RuntimeError:
                pass


broker = CampaignEventBroker()


def _find_or_create_agent_task(
    db,
    campaign_id: int,
    agent_name: str,
    default_desc: str,
) -> Task:
    task = db.scalar(
        select(Task)
        .where(Task.campaign_id == campaign_id, Task.agent_name == agent_name)
        .order_by(Task.id.asc())
    )
    if task is None:
        task = Task(
            campaign_id=campaign_id,
            agent_name=agent_name,
            task_description=default_desc,
            task_status="todo",
        )
        db.add(task)
        db.commit()
        db.refresh(task)
    return task


def _append_system_message(db, user_id: int, campaign_id: int, text: str) -> None:
    db.add(
        ChatMessage(
            user_id=user_id,
            campaign_id=campaign_id,
            role="system",
            message=text,
        )
    )
    db.commit()


def _run_campaign_worker(campaign_id: int, user_id: int) -> None:
    """Execute the CrewAI MarketingCampaignFlow safely inside a background worker thread."""
    db = SessionLocal()
    try:
        campaign = db.get(Campaign, campaign_id)
        if campaign is None:
            return

        brief = json.loads(campaign.campaign_brief)
        campaign.campaign_status = "running"
        campaign.error_message = None
        campaign.revision_count = 0
        campaign.updated_at = datetime.now(timezone.utc)

        # Reset the three core agent tasks cleanly for a fresh generation run
        for agent_name, desc in [
            (
                "Marketing Strategist",
                f"Analyze brief for {campaign.brand_name} and produce structured campaign strategy.",
            ),
            (
                "Marketing Copywriter",
                "Generate Instagram captions, Facebook ads, Google Ads, product description, and emails.",
            ),
            (
                "SEO Reviewer",
                "Audit generated copy for keyword coverage, readability, and content quality.",
            ),
        ]:
            t = _find_or_create_agent_task(db, campaign_id, agent_name, desc)
            t.task_status = "todo"
            t.task_output = None
            t.error_message = None
            t.completed_at = None
        db.commit()

        _append_system_message(
            db,
            user_id,
            campaign_id,
            "Multi-agent workflow started: Marketing Strategist -> Marketing Copywriter -> SEO Reviewer.",
        )
        broker.publish(campaign_id, "campaign_started", {"status": "running"})

        def handle_event(event: str, payload: dict[str, Any]) -> None:
            now = datetime.now(timezone.utc)
            if event == "strategist_started":
                t = _find_or_create_agent_task(
                    db, campaign_id, "Marketing Strategist", "Develop campaign strategy."
                )
                t.task_status = "in_progress"
                db.commit()
                _append_system_message(
                    db,
                    user_id,
                    campaign_id,
                    "Marketing Strategist started: Analyzing campaign brief, audience, positioning, and rollout schedule.",
                )
            elif event == "strategist_completed":
                t = _find_or_create_agent_task(
                    db, campaign_id, "Marketing Strategist", "Develop campaign strategy."
                )
                t.task_status = "completed"
                t.task_output = payload.get("output_summary", "Strategy generated.")
                t.completed_at = now
                db.commit()
                usage = payload.get("usage")
                if usage:
                    record_usage(
                        db,
                        user_id=user_id,
                        campaign_id=campaign_id,
                        provider=usage["provider"],
                        model=usage["model"],
                        input_tokens=usage.get("input_tokens"),
                        output_tokens=usage.get("output_tokens"),
                        estimated_cost=usage.get("estimated_cost"),
                    )
                _append_system_message(
                    db,
                    user_id,
                    campaign_id,
                    f"Marketing Strategist completed: {payload.get('output_summary', '')}",
                )
            elif event in ("copywriter_started", "revision_started"):
                t = _find_or_create_agent_task(
                    db, campaign_id, "Marketing Copywriter", "Write marketing copy."
                )
                t.task_status = "in_progress"
                rev = payload.get("revision", 0)
                if rev > 0:
                    c = db.get(Campaign, campaign_id)
                    if c:
                        c.campaign_status = "needs_revision"
                        c.revision_count = rev
                    _append_system_message(
                        db,
                        user_id,
                        campaign_id,
                        f"SEO Reviewer requested revision pass #{rev}. Routing back to Marketing Copywriter.",
                    )
                else:
                    _append_system_message(
                        db,
                        user_id,
                        campaign_id,
                        "Marketing Copywriter started: Drafting multi-channel social captions, ads, product copy, and emails.",
                    )
                db.commit()
            elif event == "copywriter_completed":
                t = _find_or_create_agent_task(
                    db, campaign_id, "Marketing Copywriter", "Write marketing copy."
                )
                t.task_status = "under_review"
                t.task_output = payload.get("output_summary", "Copy generated.")
                db.commit()
                usage = payload.get("usage")
                if usage:
                    record_usage(
                        db,
                        user_id=user_id,
                        campaign_id=campaign_id,
                        provider=usage["provider"],
                        model=usage["model"],
                        input_tokens=usage.get("input_tokens"),
                        output_tokens=usage.get("output_tokens"),
                        estimated_cost=usage.get("estimated_cost"),
                    )
                _append_system_message(
                    db,
                    user_id,
                    campaign_id,
                    f"Marketing Copywriter finished draft: {payload.get('output_summary', '')}",
                )
            elif event == "seo_started":
                t = _find_or_create_agent_task(
                    db, campaign_id, "SEO Reviewer", "Audit generated copy."
                )
                t.task_status = "in_progress"
                db.commit()
                rev = payload.get("revision", 0)
                pass_label = f" (revision pass #{rev})" if rev > 0 else " (initial draft)"
                _append_system_message(
                    db,
                    user_id,
                    campaign_id,
                    f"SEO Reviewer started{pass_label}: Checking keyword coverage, placement, readability, and copy quality.",
                )
            elif event == "seo_completed":
                audit = payload.get("audit", {})
                save_seo_report(db, campaign_id, audit)
                score = audit.get("seo_score", 0)
                audit_status = audit.get("audit_status", "needs_revision")

                seo_task = _find_or_create_agent_task(
                    db, campaign_id, "SEO Reviewer", "Audit generated copy."
                )
                seo_task.task_output = (
                    f"Score: {score}/100 ({audit_status}). "
                    f"Keyword coverage: {audit.get('keyword_coverage_percent', 0)}%."
                )
                if audit_status == "approved":
                    seo_task.task_status = "completed"
                    seo_task.completed_at = now
                    copy_task = _find_or_create_agent_task(
                        db, campaign_id, "Marketing Copywriter", "Write marketing copy."
                    )
                    copy_task.task_status = "completed"
                    copy_task.completed_at = now
                else:
                    seo_task.task_status = "under_review"
                db.commit()

                usage = payload.get("usage")
                if usage:
                    record_usage(
                        db,
                        user_id=user_id,
                        campaign_id=campaign_id,
                        provider=usage["provider"],
                        model=usage["model"],
                        input_tokens=usage.get("input_tokens"),
                        output_tokens=usage.get("output_tokens"),
                        estimated_cost=usage.get("estimated_cost"),
                    )
                _append_system_message(
                    db,
                    user_id,
                    campaign_id,
                    f"SEO Reviewer scored content {score}/100 (internal quality heuristic) — status: {audit_status}.",
                )

            broker.publish(campaign_id, event, payload)

        from app.crews.flow import MarketingCampaignFlow

        flow = MarketingCampaignFlow(brief=brief, on_event=handle_event)
        result = flow.kickoff()

        # Persist Markdown files into CampaignFiles registry (already rendered from winning draft)
        files_map: dict[str, str] = (
            result.get("files", {}) if isinstance(result, dict) else flow.state.files
        )
        for filename, content in files_map.items():
            upsert_campaign_file(
                db=db,
                campaign_id=campaign_id,
                filename=filename,
                content=content,
                file_type="markdown",
            )

        # Keep latest SEOReport row synced with the winning draft if an earlier pass scored higher
        winning_audit = flow.state.best_seo_audit or flow.state.seo_audit
        if (
            winning_audit is not None
            and flow.state.best_revision_pass != flow.state.revision_count
        ):
            save_seo_report(db, campaign_id, winning_audit.model_dump())
            seo_task = db.scalar(
                select(Task).where(
                    Task.campaign_id == campaign_id, Task.agent_name == "SEO Reviewer"
                )
            )
            if seo_task:
                seo_task.task_output = (
                    f"Retained best pass #{flow.state.best_revision_pass}: "
                    f"{winning_audit.seo_score}/100 ({winning_audit.audit_status}). "
                    f"Keyword coverage: {winning_audit.keyword_coverage_percent}%."
                )
            _append_system_message(
                db,
                user_id,
                campaign_id,
                (
                    f"Kept highest-scoring draft from pass #{flow.state.best_revision_pass} "
                    f"({winning_audit.seo_score}/100) over lower-scoring final revision."
                ),
            )

        # Ensure tasks reflect final completion even if max revision cap was reached
        for agent_name in ("Marketing Strategist", "Marketing Copywriter", "SEO Reviewer"):
            t = db.scalar(
                select(Task).where(
                    Task.campaign_id == campaign_id, Task.agent_name == agent_name
                )
            )
            if t and t.task_status != "completed":
                t.task_status = "completed"
                t.completed_at = datetime.now(timezone.utc)

        campaign = db.get(Campaign, campaign_id)
        if campaign:
            campaign.campaign_status = "completed"
            campaign.revision_count = flow.state.revision_count
            campaign.error_message = None
            if flow.state.strategy and flow.state.strategy.campaign_name:
                campaign.campaign_name = flow.state.strategy.campaign_name
            campaign.updated_at = datetime.now(timezone.utc)
        db.commit()

        _append_system_message(
            db,
            user_id,
            campaign_id,
            f"Campaign completed with {len(files_map)} editable Markdown files saved to your Workspace.",
        )
        broker.publish(
            campaign_id,
            "campaign_completed",
            {
                "status": "completed",
                "file_count": len(files_map),
                "revision_count": flow.state.revision_count,
                "seo_score": flow.state.seo_audit.seo_score if flow.state.seo_audit else None,
            },
        )
    except Exception as exc:
        logger.exception("Campaign %d execution failed: %s", campaign_id, exc)
        db.rollback()
        err_msg = str(exc)
        campaign = db.get(Campaign, campaign_id)
        if campaign:
            campaign.campaign_status = "failed"
            campaign.error_message = err_msg[:1500]
            campaign.updated_at = datetime.now(timezone.utc)
        in_progress_tasks = db.scalars(
            select(Task).where(
                Task.campaign_id == campaign_id,
                Task.task_status.in_(["in_progress", "under_review"]),
            )
        ).all()
        for t in in_progress_tasks:
            t.task_status = "failed"
            t.error_message = err_msg[:1000]
        db.commit()
        _append_system_message(
            db, user_id, campaign_id, f"Workflow failed: {err_msg[:300]}"
        )
        broker.publish(campaign_id, "campaign_failed", {"status": "failed", "error": err_msg})
    finally:
        broker.release(campaign_id)
        db.close()


def trigger_campaign_generation(campaign_id: int, user_id: int) -> bool:
    """Enqueue campaign execution on a daemon background thread.

    Returns False if the campaign is already executing.
    """
    if not broker.try_acquire(campaign_id):
        return False

    thread = threading.Thread(
        target=_run_campaign_worker,
        args=(campaign_id, user_id),
        name=f"marketforge-campaign-{campaign_id}",
        daemon=True,
    )
    thread.start()
    return True
