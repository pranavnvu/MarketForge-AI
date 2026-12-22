"""CrewAI sequential crew builders, structured output parsers, and Markdown renderers."""

from collections import Counter
import json
import re
from typing import Any

from app.agents.copywriter import create_copywriter_agent
from app.agents.seo_reviewer import create_seo_reviewer_agent
from app.agents.strategist import create_strategist_agent
from app.agents.tools import SCORE_BASIS_DISCLAIMER, compute_seo_metrics
from app.core.llm import LLMUsageSnapshot, extract_token_usage
from app.crews.calendar import (
    assign_items_to_days,
    format_day_assignment_heading,
    format_schedule_summary_for_prompt,
    map_channel_days,
    normalize_strategy_calendar,
    render_content_calendar_markdown,
)
from app.schemas.crew_outputs import (
    CampaignStrategyOutput,
    MarketingContentOutput,
    SEOAuditOutput,
)
from app.tasks.marketing_tasks import (
    build_copywriting_task,
    build_seo_review_task,
    build_strategy_task,
)


def _extract_json_dict(raw_text: str) -> dict[str, Any]:
    """Safely extract a JSON object from raw LLM output text."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        text = fence_match.group(1).strip()
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        parsed = json.loads(text[start : end + 1])
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("Unable to parse structured JSON output from CrewAI task result.")


def _parse_pydantic(task_output: Any, model_cls: type):
    """Extract a validated Pydantic model from CrewAI task/crew output."""
    pydantic_obj = getattr(task_output, "pydantic", None)
    if isinstance(pydantic_obj, model_cls):
        return pydantic_obj
    if pydantic_obj is not None and hasattr(pydantic_obj, "model_dump"):
        return model_cls.model_validate(pydantic_obj.model_dump())

    json_dict = getattr(task_output, "json_dict", None)
    if isinstance(json_dict, dict):
        return model_cls.model_validate(json_dict)

    raw = getattr(task_output, "raw", "") or str(task_output)
    return model_cls.model_validate(_extract_json_dict(raw))


def flatten_content_for_seo(content: MarketingContentOutput) -> str:
    """Combine all generated marketing copy into a single text document for SEO auditing."""
    sections: list[str] = []

    if content.product_description:
        sections.append("# Product Description\n" + content.product_description)

    if content.instagram_captions:
        sections.append(
            "## Instagram Captions\n" + "\n\n".join(content.instagram_captions)
        )

    if content.facebook_ads:
        sections.append("## Facebook Ads\n" + "\n\n".join(content.facebook_ads))

    if content.google_ads:
        ad_lines: list[str] = []
        for idx, ad in enumerate(content.google_ads, start=1):
            ad_lines.append(f"### Google Ad Set {idx}")
            ad_lines.extend(ad.headlines)
            ad_lines.extend(ad.descriptions)
        sections.append("## Google Ads\n" + "\n".join(ad_lines))

    if content.marketing_emails:
        email_lines: list[str] = []
        for idx, email in enumerate(content.marketing_emails, start=1):
            email_lines.append(
                f"### Email {idx}: {email.subject_line}\n"
                f"{email.preview_text}\n\n{email.body_markdown}"
            )
        sections.append("## Marketing Emails\n" + "\n\n".join(email_lines))

    return "\n\n".join(sections).strip()


def run_strategy_crew(
    brief: dict[str, Any],
    llm,
    provider: str,
    model: str,
    verbose: bool = False,
) -> tuple[CampaignStrategyOutput, LLMUsageSnapshot]:
    """Run Agent 1 (Marketing Strategist) in a focused single-step Crew."""
    from crewai import Crew, Process

    strategist = create_strategist_agent(llm=llm, verbose=verbose)
    task = build_strategy_task(agent=strategist, brief=brief)
    crew = Crew(
        agents=[strategist],
        tasks=[task],
        process=Process.sequential,
        verbose=verbose,
    )
    crew_output = crew.kickoff()
    strategy = _parse_pydantic(crew_output, CampaignStrategyOutput)
    strategy = normalize_strategy_calendar(strategy, brief)
    usage = extract_token_usage(crew_output, provider=provider, model=model)
    return strategy, usage


def run_copywriting_crew(
    brief: dict[str, Any],
    strategy: CampaignStrategyOutput,
    llm,
    provider: str,
    model: str,
    revision_feedback: str | None = None,
    previous_content: MarketingContentOutput | None = None,
    verbose: bool = False,
) -> tuple[MarketingContentOutput, LLMUsageSnapshot]:
    """Run Agent 2 (Marketing Copywriter) using the strategy and optional SEO feedback."""
    from crewai import Crew, Process

    # Send compact strategy JSON + concise schedule summary to avoid repeating huge calendar arrays
    lean_strategy = strategy.model_dump(exclude={"content_calendar"})
    copywriter = create_copywriter_agent(llm=llm, verbose=verbose)
    task = build_copywriting_task(
        agent=copywriter,
        brief=brief,
        strategy_json=json.dumps(lean_strategy, indent=2),
        schedule_summary=format_schedule_summary_for_prompt(strategy),
        revision_feedback=revision_feedback,
        previous_content_json=(
            previous_content.model_dump_json(indent=2) if previous_content else None
        ),
        target_keywords=strategy.keyword_suggestions,
    )
    crew = Crew(
        agents=[copywriter],
        tasks=[task],
        process=Process.sequential,
        verbose=verbose,
    )
    crew_output = crew.kickoff()
    content = _parse_pydantic(crew_output, MarketingContentOutput)
    usage = extract_token_usage(crew_output, provider=provider, model=model)
    return content, usage


def reconcile_seo_audit(
    deterministic_metrics: dict[str, Any],
    llm_audit: SEOAuditOutput | None,
    threshold: int = 75,
) -> SEOAuditOutput:
    """Ground SEO audit metrics in deterministic tool calculations while keeping LLM insights."""
    merged_issues = list(deterministic_metrics["issues"])
    merged_recommendations = list(deterministic_metrics["recommendations"])

    if llm_audit is not None:
        existing_issues_lower = {i.lower() for i in merged_issues}
        for issue in llm_audit.issues:
            if issue.strip() and issue.strip().lower() not in existing_issues_lower:
                merged_issues.append(issue.strip())
                existing_issues_lower.add(issue.strip().lower())

        existing_recs_lower = {r.lower() for r in merged_recommendations}
        for rec in llm_audit.recommendations:
            if rec.strip() and rec.strip().lower() not in existing_recs_lower:
                merged_recommendations.append(rec.strip())
                existing_recs_lower.add(rec.strip().lower())

    score = float(deterministic_metrics["seo_score"])
    status = "approved" if score >= threshold else "needs_revision"
    readability_assessment = (
        llm_audit.readability_assessment
        if llm_audit and llm_audit.readability_assessment.strip()
        else deterministic_metrics["readability_assessment"]
    )

    return SEOAuditOutput(
        seo_score=score,
        keyword_coverage=deterministic_metrics["keyword_coverage"],
        keyword_coverage_percent=deterministic_metrics["keyword_coverage_percent"],
        readability_score=deterministic_metrics["readability_score"],
        readability_assessment=readability_assessment,
        missing_keywords=deterministic_metrics["missing_keywords"],
        issues=merged_issues,
        recommendations=merged_recommendations,
        audit_status=status,
        score_basis=SCORE_BASIS_DISCLAIMER,
    )


def run_seo_review_crew(
    content: MarketingContentOutput,
    target_keywords: list[str],
    llm,
    provider: str,
    model: str,
    threshold: int = 75,
    verbose: bool = False,
) -> tuple[SEOAuditOutput, LLMUsageSnapshot]:
    """Run Agent 3 (SEO Reviewer) and ground scores with deterministic text metrics."""
    from crewai import Crew, Process

    combined_copy = flatten_content_for_seo(content)
    deterministic = compute_seo_metrics(
        content_text=combined_copy,
        target_keywords=target_keywords,
        threshold=threshold,
    )

    reviewer = create_seo_reviewer_agent(llm=llm, verbose=verbose)
    task = build_seo_review_task(
        agent=reviewer,
        target_keywords=target_keywords,
        content_text=combined_copy,
        approval_threshold=threshold,
    )
    crew = Crew(
        agents=[reviewer],
        tasks=[task],
        process=Process.sequential,
        verbose=verbose,
    )
    crew_output = crew.kickoff()
    usage = extract_token_usage(crew_output, provider=provider, model=model)

    try:
        llm_audit = _parse_pydantic(crew_output, SEOAuditOutput)
    except Exception:
        llm_audit = None

    final_audit = reconcile_seo_audit(
        deterministic_metrics=deterministic,
        llm_audit=llm_audit,
        threshold=threshold,
    )
    return final_audit, usage


def run_sequential_campaign_crew(
    brief: dict[str, Any],
    llm,
    provider: str,
    model: str,
    threshold: int = 75,
    verbose: bool = False,
) -> tuple[CampaignStrategyOutput, MarketingContentOutput, SEOAuditOutput, LLMUsageSnapshot]:
    """Execute Strategist -> Copywriter -> SEO Reviewer in a single sequential Crew."""
    from crewai import Crew, Process

    strategist = create_strategist_agent(llm=llm, verbose=verbose)
    copywriter = create_copywriter_agent(llm=llm, verbose=verbose)
    reviewer = create_seo_reviewer_agent(llm=llm, verbose=verbose)

    strategy_task = build_strategy_task(agent=strategist, brief=brief)
    copy_task = build_copywriting_task(
        agent=copywriter, brief=brief, context_tasks=[strategy_task]
    )
    seo_task = build_seo_review_task(
        agent=reviewer,
        context_tasks=[strategy_task, copy_task],
        approval_threshold=threshold,
    )

    crew = Crew(
        agents=[strategist, copywriter, reviewer],
        tasks=[strategy_task, copy_task, seo_task],
        process=Process.sequential,
        verbose=verbose,
    )
    crew_output = crew.kickoff()

    strategy = _parse_pydantic(strategy_task.output, CampaignStrategyOutput)
    strategy = normalize_strategy_calendar(strategy, brief)
    content = _parse_pydantic(copy_task.output, MarketingContentOutput)
    deterministic = compute_seo_metrics(
        content_text=flatten_content_for_seo(content),
        target_keywords=strategy.keyword_suggestions,
        threshold=threshold,
    )
    try:
        llm_audit = _parse_pydantic(seo_task.output, SEOAuditOutput)
    except Exception:
        llm_audit = None
    audit = reconcile_seo_audit(deterministic, llm_audit, threshold=threshold)
    usage = extract_token_usage(crew_output, provider=provider, model=model)
    return strategy, content, audit, usage


def render_seo_audit_markdown(seo_audit: SEOAuditOutput) -> str:
    """Render an SEOAuditOutput into the editable seo_audit.md report."""
    kw_rows = "\n".join(
        f"| `{kw}` | {count} | {'Covered' if count > 0 else 'Missing'} |"
        for kw, count in seo_audit.keyword_coverage.items()
    )
    seo_md = (
        f"# SEO & Content Quality Audit\n\n"
        f"> **Methodology Notice:** {seo_audit.score_basis}\n\n"
        f"- **SEO Content-Quality Score:** {seo_audit.seo_score}/100\n"
        f"- **Keyword Coverage:** {seo_audit.keyword_coverage_percent}%\n"
        f"- **Readability (Flesch Reading Ease):** {seo_audit.readability_score}/100\n"
        f"- **Audit Status:** `{seo_audit.audit_status}`\n\n"
        f"## Readability Assessment\n{seo_audit.readability_assessment}\n\n"
        f"## Keyword Coverage\n"
        "| Keyword | Occurrences | Status |\n"
        "| :--- | ---: | :--- |\n"
        f"{kw_rows}\n\n"
        f"## Missing Keywords\n"
        + (
            "\n".join(f"- `{kw}`" for kw in seo_audit.missing_keywords)
            if seo_audit.missing_keywords
            else "_All target keywords appear in the generated copy._"
        )
        + "\n\n## Identified Issues\n"
        + (
            "\n".join(f"- {issue}" for issue in seo_audit.issues)
            if seo_audit.issues
            else "_No major content-quality issues detected._"
        )
        + "\n\n## Optimization Recommendations\n"
        + (
            "\n".join(f"- {rec}" for rec in seo_audit.recommendations)
            if seo_audit.recommendations
            else "_Content meets quality criteria._"
        )
        + "\n"
    )
    return seo_md.strip() + "\n"


def _normalize_markdown_headings(markdown: str) -> str:
    """Fix missing spaces after '#' (e.g. '#ColdBrew' -> '# ColdBrew') for valid Markdown."""
    return re.sub(r"(?m)^(#{1,6})([^\s#])", r"\1 \2", markdown)


def _clean_google_ad_line(text: str, max_len: int) -> str:
    """Strip hashtags and non-ASCII symbols/emojis and trim cleanly to Google Ads character limits."""
    # Remove hashtags (Google Ads discourages/disallows #tags in search copy)
    cleaned = re.sub(r"#\w+", "", text)
    # Remove emojis / pictographs while preserving standard printable punctuation
    cleaned = re.sub(
        r"[\U00010000-\U0010ffff\u2600-\u27bf\ufe0f]",
        "",
        cleaned,
    )
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -–—•·|")
    if len(cleaned) <= max_len:
        return cleaned
    trimmed = cleaned[:max_len].rsplit(" ", 1)[0].rstrip(" ,.;:-–—")
    return trimmed if trimmed else cleaned[:max_len].rstrip()


def render_campaign_markdown_files(
    strategy: CampaignStrategyOutput,
    content: MarketingContentOutput,
    seo_audit: SEOAuditOutput,
) -> dict[str, str]:
    """Render structured campaign outputs into duration-aligned editable Markdown files."""
    # Ensure phases and Day 1..N calendar always exist even when called directly in tests
    if not strategy.content_calendar or not strategy.campaign_phases:
        strategy = normalize_strategy_calendar(
            strategy,
            {"campaign_duration": f"{strategy.campaign_duration_days} days"},
        )

    total_days = strategy.campaign_duration_days
    channel_counts = Counter(entry.channel for entry in strategy.content_calendar)

    # strategy.md
    audience_md = "\n\n".join(
        [
            f"### {seg.segment}\n"
            f"- **Demographics:** {seg.demographics}\n"
            f"- **Pain Points:** {', '.join(seg.pain_points) or 'N/A'}\n"
            f"- **Motivations:** {', '.join(seg.motivations) or 'N/A'}"
            for seg in strategy.target_audience
        ]
    )
    channels_md = "\n".join(
        [
            f"| {ch.channel} | {ch.role} | {', '.join(ch.content_formats)} | "
            f"{channel_counts.get(ch.channel, 0)} scheduled day(s) in `content_calendar.md` |"
            for ch in strategy.marketing_channels
        ]
    )
    phases_md = "\n".join(
        f"| Day {p.start_day}–{p.end_day} | **{p.name}** | {p.objective} | {p.key_message} |"
        for p in strategy.campaign_phases
    )
    strategy_md = (
        f"# {strategy.campaign_name} — {total_days}-Day Campaign Strategy\n\n"
        f"**Campaign Duration:** {total_days} days (Day 1 – Day {total_days}) &nbsp;|&nbsp; "
        f"**Full Schedule:** see `content_calendar.md`\n\n"
        f"## Brand Positioning\n{strategy.brand_positioning}\n\n"
        f"## Target Audience\n{audience_md or '_No segments provided._'}\n\n"
        f"## Marketing Objectives\n"
        + "\n".join(f"- {obj}" for obj in strategy.marketing_objectives)
        + f"\n\n## {total_days}-Day Phased Rollout\n"
        "| Window | Phase | Objective | Key Message |\n"
        "| :--- | :--- | :--- | :--- |\n"
        f"{phases_md}\n\n"
        "## Marketing Channels\n"
        "| Channel | Role | Content Formats | Calendar Allocation |\n"
        "| :--- | :--- | :--- | :--- |\n"
        f"{channels_md}\n\n"
        f"## Content Strategy\n{strategy.content_strategy}\n\n"
        f"## Campaign Messaging Pillars\n"
        + "\n".join(f"- {msg}" for msg in strategy.campaign_messaging)
        + "\n\n## Target SEO Keywords\n"
        + "\n".join(f"- `{kw}`" for kw in strategy.keyword_suggestions)
        + "\n"
    )

    # content_calendar.md
    calendar_md = render_content_calendar_markdown(strategy)

    # instagram_captions.md (mapped to scheduled Instagram days)
    ig_days = assign_items_to_days(
        len(content.instagram_captions),
        map_channel_days(strategy, ("instagram", "ig")),
    )
    instagram_blocks = []
    for idx, caption in enumerate(content.instagram_captions, start=1):
        sched = format_day_assignment_heading(ig_days[idx - 1])
        header = f"## Variation {idx}" + (f" — {sched}" if sched else "")
        instagram_blocks.append(f"{header}\n\n{caption}")
    instagram_md = (
        f"# Instagram Captions ({total_days}-Day Rollout)\n\n"
        + "\n\n---\n\n".join(instagram_blocks)
    )

    # facebook_ads.md (mapped to scheduled Facebook days)
    fb_days = assign_items_to_days(
        len(content.facebook_ads),
        map_channel_days(strategy, ("facebook", "fb", "meta")),
    )
    facebook_blocks = []
    for idx, ad in enumerate(content.facebook_ads, start=1):
        sched = format_day_assignment_heading(fb_days[idx - 1])
        header = f"## Ad Variation {idx}" + (f" — {sched}" if sched else "")
        facebook_blocks.append(f"{header}\n\n{ad}")
    facebook_md = (
        f"# Facebook Advertisements ({total_days}-Day Rollout)\n\n"
        + "\n\n---\n\n".join(facebook_blocks)
    )

    # google_ads.md (mapped to scheduled Google Ads days)
    gg_days = assign_items_to_days(
        len(content.google_ads),
        map_channel_days(strategy, ("google", "search", "sem")),
    )
    google_blocks: list[str] = []
    for idx, ad_set in enumerate(content.google_ads, start=1):
        sched = format_day_assignment_heading(gg_days[idx - 1])
        header = f"## Ad Set {idx}" + (f" — {sched}" if sched else "")
        clean_headlines = [
            item for item in (_clean_google_ad_line(h, 30) for h in ad_set.headlines) if item
        ]
        clean_descriptions = [
            item for item in (_clean_google_ad_line(d, 90) for d in ad_set.descriptions) if item
        ]
        headlines = "\n".join(f"- {h}" for h in clean_headlines)
        descriptions = "\n".join(f"- {d}" for d in clean_descriptions)
        google_blocks.append(
            f"{header}\n\n### Headlines (<=30 chars)\n{headlines}\n\n"
            f"### Descriptions (<=90 chars)\n{descriptions}"
        )
    google_md = f"# Google Ads Copy ({total_days}-Day Rollout)\n\n" + (
        "\n\n---\n\n".join(google_blocks) or "_No ad sets generated._"
    )

    # product_description.md
    product_md = _normalize_markdown_headings(content.product_description.strip())
    if not product_md.startswith("#"):
        product_md = f"# Product Description\n\n{product_md}"
    if content.brand_voice_notes:
        product_md += f"\n\n---\n\n> **Brand Voice Notes:** {content.brand_voice_notes}\n"

    # marketing_emails.md (mapped to scheduled Email days)
    em_days = assign_items_to_days(
        len(content.marketing_emails),
        map_channel_days(strategy, ("email", "newsletter", "lifecycle")),
    )
    email_blocks = []
    for idx, email in enumerate(content.marketing_emails, start=1):
        sched = format_day_assignment_heading(em_days[idx - 1])
        header = f"## Email {idx}" + (f" — {sched}" if sched else "")
        email_blocks.append(
            f"{header}\n\n"
            f"**Subject:** {email.subject_line}\n\n"
            f"**Preview Text:** {email.preview_text}\n\n"
            f"{email.body_markdown}"
        )
    emails_md = f"# Marketing Emails ({total_days}-Day Rollout)\n\n" + (
        "\n\n---\n\n".join(email_blocks) or "_No emails generated._"
    )

    # seo_audit.md
    seo_md = render_seo_audit_markdown(seo_audit)

    return {
        "strategy.md": strategy_md.strip() + "\n",
        "content_calendar.md": calendar_md.strip() + "\n",
        "instagram_captions.md": instagram_md.strip() + "\n",
        "facebook_ads.md": facebook_md.strip() + "\n",
        "google_ads.md": google_md.strip() + "\n",
        "product_description.md": product_md.strip() + "\n",
        "marketing_emails.md": emails_md.strip() + "\n",
        "seo_audit.md": seo_md,
    }
