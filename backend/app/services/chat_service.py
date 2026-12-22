"""AI Workspace chat assistant handling follow-up questions and file revisions."""

import json
import re
from typing import Any

from sqlalchemy.orm import Session

from app.agents.tools import compute_seo_metrics
from app.core.config import settings
from app.core.llm import LLMConfigurationError, build_crew_llm_with_fallback, estimate_cost
from app.core.logging import get_logger
from app.crews.crew import render_seo_audit_markdown
from app.models.entities import Campaign, CampaignFile, ChatMessage
from app.schemas.crew_outputs import SEOAuditOutput
from app.services.campaign_service import save_seo_report, upsert_campaign_file
from app.services.usage_service import record_usage

logger = get_logger(__name__)


def _extract_response_and_tokens(raw_response: Any) -> tuple[str, int | None, int | None]:
    """Support string or OpenAI-style dict/object responses from CrewAI LLM.call."""
    if isinstance(raw_response, str):
        return raw_response, None, None
    if isinstance(raw_response, dict):
        text = str(raw_response.get("content", raw_response))
        usage = raw_response.get("usage") or {}
        in_tok = usage.get("prompt_tokens") if isinstance(usage, dict) else None
        out_tok = usage.get("completion_tokens") if isinstance(usage, dict) else None
        return text, in_tok, out_tok
    return str(raw_response), None, None


def _extract_target_keywords(campaign: Campaign) -> list[str]:
    """Parse keywords from the campaign's latest SEO report or strategy.md."""
    if campaign.seo_reports:
        raw_cov = campaign.seo_reports[0].keyword_coverage
        try:
            cov = json.loads(raw_cov)
            if isinstance(cov, dict) and cov:
                return list(cov.keys())
        except (ValueError, TypeError):
            pass

    for f in campaign.files:
        if f.filename == "strategy.md":
            match = re.search(r"## Target SEO Keywords\s*([\s\S]*?)(\n## |\Z)", f.file_content)
            if match:
                return [
                    line.strip().lstrip("-*").strip(" `")
                    for line in match.group(1).splitlines()
                    if line.strip().startswith(("-", "*"))
                ]
    return []


def handle_workspace_chat(
    db: Session,
    user_id: int,
    campaign: Campaign,
    user_text: str,
) -> tuple[ChatMessage, ChatMessage, list[CampaignFile]]:
    """Persist user message, invoke configured LLM with campaign context, and apply requested file edits."""
    user_msg = ChatMessage(
        user_id=user_id,
        campaign_id=campaign.id,
        role="user",
        message=user_text.strip(),
    )
    db.add(user_msg)
    db.commit()
    db.refresh(user_msg)

    # Assemble recent conversation history (exclude system logs and prior provider error messages)
    recent_history = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.campaign_id == campaign.id,
            ChatMessage.role.in_(("user", "assistant")),
        )
        .order_by(ChatMessage.id.desc())
        .limit(10)
        .all()
    )
    recent_history.reverse()
    recent_history = [
        m
        for m in recent_history
        if not (
            m.role == "assistant"
            and m.message.startswith("I encountered an error calling the configured LLM provider:")
        )
    ]

    file_context_parts = [
        f"### FILE: {f.filename}\n{f.file_content}"
        for f in campaign.files
    ]
    file_context = "\n\n".join(file_context_parts) or "No files generated yet."

    system_prompt = (
        "You are MarketForge AI, a senior multi-agent marketing workspace assistant. "
        "You help users refine campaign strategy, social media captions, ads, product descriptions, "
        "emails, and SEO quality.\n\n"
        "IMPORTANT RESPONSE FORMAT:\n"
        "- Give a clear, concise explanation in plain Markdown.\n"
        "- When the user asks to update, rewrite, edit, or create a campaign Markdown file, "
        "you MUST include the complete updated file wrapped in these exact tags "
        "(do NOT wrap the tags inside code fences/backticks):\n"
        "<<<FILE:filename.md>>>\n<complete updated markdown content>\n<<<END_FILE>>>\n"
        "- Always use the exact filename from the workspace list (e.g. instagram_captions.md).\n"
        "- Never fabricate search rankings or fake token usage metrics."
    )

    messages: list[dict[str, str]] = [
        {"role": "system", "content": system_prompt},
        {
            "role": "system",
            "content": (
                f"Active Campaign: {campaign.campaign_name} (Brand: {campaign.brand_name})\n"
                f"Brief: {campaign.campaign_brief[:1500]}\n\n"
                f"Workspace Markdown Files:\n{file_context}"
            ),
        },
    ]
    for msg in recent_history:
        if msg.role in ("user", "assistant"):
            messages.append({"role": msg.role, "content": msg.message})

    updated_files: list[CampaignFile] = []
    try:
        llm, resolved_provider, resolved_model = build_crew_llm_with_fallback(temperature=0.45)
        raw_reply = llm.call(messages)
        reply_text, in_tok, out_tok = _extract_response_and_tokens(raw_reply)
        cost = estimate_cost(resolved_provider, resolved_model, in_tok, out_tok)
        record_usage(
            db=db,
            user_id=user_id,
            campaign_id=campaign.id,
            provider=resolved_provider,
            model=resolved_model,
            input_tokens=in_tok,
            output_tokens=out_tok,
            estimated_cost=cost,
        )
    except LLMConfigurationError as exc:
        reply_text = (
            f"**LLM Not Configured:** {exc}\n\n"
            "Once your API key (or Ollama local server) is configured in `backend/.env`, "
            "I can draft revisions, answer strategy follow-ups, and directly update your Markdown files."
        )
    except Exception as exc:
        logger.exception("Workspace chat error for campaign %d: %s", campaign.id, exc)
        reply_text = f"I encountered an error calling the configured LLM provider: `{exc}`"

    # Extract and apply any requested file updates
    file_matches = re.findall(
        r"<<<FILE:([a-zA-Z0-9._\- ]+)>>>\s*([\s\S]*?)\s*<<<END_FILE>>>",
        reply_text,
    )
    cleaned_reply = re.sub(
        r"<<<FILE:[a-zA-Z0-9._\- ]+>>>[\s\S]*?<<<END_FILE>>>",
        "",
        reply_text,
    ).strip()

    for fname, fcontent in file_matches:
        saved = upsert_campaign_file(
            db=db,
            campaign_id=campaign.id,
            filename=fname.strip(),
            content=fcontent.strip() + "\n",
        )
        updated_files.append(saved)

    if updated_files:
        file_names = ", ".join(f"`{f.filename}`" for f in updated_files)
        if not cleaned_reply:
            cleaned_reply = f"Updated workspace file(s): {file_names}."
        else:
            cleaned_reply += f"\n\n**Updated files:** {file_names}"

        # Re-run deterministic SEO audit across updated campaign copy
        db.refresh(campaign)
        keywords = _extract_target_keywords(campaign)
        if keywords:
            combined_copy = "\n\n".join(
                f.file_content
                for f in campaign.files
                if f.filename not in ("strategy.md", "seo_audit.md", "content_calendar.md")
            )
            audit = compute_seo_metrics(
                content_text=combined_copy,
                target_keywords=keywords,
                threshold=settings.SEO_APPROVAL_THRESHOLD,
            )
            save_seo_report(db, campaign.id, audit)
            seo_md = render_seo_audit_markdown(SEOAuditOutput.model_validate(audit))
            upsert_campaign_file(
                db=db,
                campaign_id=campaign.id,
                filename="seo_audit.md",
                content=seo_md,
                file_type="markdown",
            )

    assistant_msg = ChatMessage(
        user_id=user_id,
        campaign_id=campaign.id,
        role="assistant",
        message=cleaned_reply,
    )
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    return user_msg, assistant_msg, updated_files
