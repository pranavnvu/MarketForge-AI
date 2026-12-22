"""CrewAI task builders for strategy, duration-aware copywriting, revision, and SEO review."""

import json
from typing import Any

from app.crews.calendar import parse_campaign_duration_days, recommended_asset_counts
from app.schemas.crew_outputs import (
    CampaignStrategyOutput,
    MarketingContentOutput,
    SEOAuditOutput,
)


def _format_brief(brief: dict[str, Any]) -> str:
    platforms = brief.get("preferred_platforms") or []
    platforms_str = ", ".join(platforms) if isinstance(platforms, list) else str(platforms)
    duration_days = parse_campaign_duration_days(brief.get("campaign_duration"))
    return (
        f"Brand Name: {brief.get('brand_name', '')}\n"
        f"Product / Service: {brief.get('product_name', '')}\n"
        f"Product Description: {brief.get('product_description', '')}\n"
        f"Target Audience: {brief.get('target_audience', '')}\n"
        f"Target Location: {brief.get('target_location', 'Global')}\n"
        f"Marketing Objectives: {brief.get('marketing_objectives', '')}\n"
        f"Campaign Budget: {brief.get('campaign_budget', 'Not specified')}\n"
        f"Preferred Platforms: {platforms_str}\n"
        f"Brand Tone / Voice: {brief.get('brand_tone', 'Modern and engaging')}\n"
        f"Campaign Duration: {brief.get('campaign_duration', f'{duration_days} days')} "
        f"(EXACTLY {duration_days} days: Day 1 through Day {duration_days})\n"
        f"Additional Instructions: {brief.get('additional_instructions', 'None')}\n"
    )


def build_strategy_task(agent, brief: dict[str, Any]):
    """Create the initial campaign strategy task for the Marketing Strategist."""
    from crewai import Task

    duration_days = parse_campaign_duration_days(brief.get("campaign_duration"))
    sample_count = min(duration_days, 14)

    return Task(
        description=(
            "Analyze the following marketing campaign brief and create a comprehensive, "
            f"conversion-focused **{duration_days}-day** campaign strategy.\n\n"
            f"{_format_brief(brief)}\n"
            "Requirements:\n"
            "- Propose a strong `campaign_name`.\n"
            f"- Set `campaign_duration_days` to exactly `{duration_days}`.\n"
            "- Define a crisp `brand_positioning` statement grounded strictly in facts from the brief.\n"
            "- Break down 2-3 specific `target_audience` segments with demographics, pain_points, and motivations.\n"
            "- List measurable, realistic `marketing_objectives` proportional to the campaign budget "
            "(never invent unrealistically low impression targets or fake customer counts).\n"
            "- Detail `marketing_channels` aligned with the preferred platforms and budget. "
            "Keep cadence math accurate and consistent with the exact number of campaign days.\n"
            f"- Create sequential `campaign_phases` covering EXACTLY Day 1 through Day {duration_days} "
            "with no gaps or overlaps (e.g., Tease & Problem Awareness -> Solution & Product Proof -> "
            "Social Proof & Engagement -> Conversion & Urgency).\n"
            f"- Populate `content_calendar` with Day-by-Day execution items (day, phase, channel, "
            f"content_format, topic, cta) covering Day 1 through Day {duration_days} "
            f"(provide at least {sample_count} key milestone days — all {duration_days} if concise — "
            "distributed across ALL preferred platforms).\n"
            "- Provide a clear `content_strategy` narrative and 4-6 `campaign_messaging` pillars.\n"
            "- Recommend EXACTLY 6 to 8 high-impact SEO `keyword_suggestions`.\n"
            "- Keep EVERY keyword short and natural (2 to 3 words each, plain phrasing that fits "
            "effortlessly into headlines and ad copy — avoid awkward 4+ word phrases)."
        ),
        expected_output=(
            "A valid JSON object conforming to CampaignStrategyOutput with campaign_name, "
            f"campaign_duration_days ({duration_days}), brand_positioning, target_audience, "
            "marketing_objectives, marketing_channels, campaign_phases, content_calendar, "
            "content_strategy, campaign_messaging, and 6-8 concise keyword_suggestions."
        ),
        agent=agent,
        output_pydantic=CampaignStrategyOutput,
    )


def build_copywriting_task(
    agent,
    brief: dict[str, Any],
    context_tasks: list | None = None,
    strategy_json: str | None = None,
    schedule_summary: str | None = None,
    revision_feedback: str | None = None,
    previous_content_json: str | None = None,
    target_keywords: list[str] | None = None,
):
    """Create a duration-aligned copywriting (or surgical SEO revision) task."""
    from crewai import Task

    duration_days = parse_campaign_duration_days(brief.get("campaign_duration"))
    counts = recommended_asset_counts(duration_days)

    strategy_block = ""
    if strategy_json:
        strategy_block = f"\nApproved Campaign Strategy (JSON):\n{strategy_json}\n"

    schedule_block = ""
    if schedule_summary:
        schedule_block = (
            "\nCAMPAIGN EXECUTION SCHEDULE (ALIGN EVERY ASSET TO THESE PHASES):\n"
            f"{schedule_summary}\n"
            "Order your variations sequentially across the campaign phases from Day 1 "
            f"(Tease/Awareness) through Day {duration_days} (Conversion/Urgency).\n"
        )

    keyword_checklist = ""
    if target_keywords:
        lines = "\n".join(f'  - "{kw}"' for kw in target_keywords)
        keyword_checklist = (
            "\nMANDATORY EXACT-PHRASE KEYWORD CHECKLIST "
            "(include EVERY phrase verbatim at least once — 2-3 primary keywords in `#`/`##` headings "
            "and in the opening sentence of `product_description`):\n"
            f"{lines}\n"
        )

    revision_block = ""
    if revision_feedback:
        prev_block = (
            "\nCURRENT BEST DRAFT (EDIT THIS — DO NOT DISCARD WORKING KEYWORDS):\n"
            f"{previous_content_json}\n"
            if previous_content_json
            else ""
        )
        revision_block = (
            "\nCRITICAL — SURGICAL REVISION PASS:\n"
            f"{revision_feedback}\n"
            f"{prev_block}\n"
            "STRICT REVISION RULES (MUST FOLLOW ALL):\n"
            "1. KEEP every target keyword that already appears in the best draft above.\n"
            "2. INSERT every missing target keyword verbatim inside natural headings, social hooks, "
            "or product benefit bullets (at least once each, max 3 times each to avoid stuffing).\n"
            "3. LIFT READABILITY: split every sentence longer than 12 words into two short sentences. "
            "Replace clunky multi-syllable words with crisp, everyday 1-2 syllable words.\n"
            "4. Ensure `product_description` starts with a `# ` headline (space after `#`) containing a primary keyword "
            "and uses clear `## ` subheadings and bullet points.\n"
            "5. Include clear CTA verbs (e.g., Shop, Order, Try, Get, Claim, Discover) across ads, "
            "captions, and emails.\n"
            "6. Keep total copy depth rich (around 420-650 words across all assets combined).\n"
        )

    return Task(
        description=(
            f"Using the campaign brief and the **{duration_days}-day** Marketing Strategist plan, "
            "generate high-converting, easy-to-read, phase-aligned marketing assets.\n\n"
            f"{_format_brief(brief)}"
            f"{schedule_block}"
            f"{strategy_block}"
            f"{keyword_checklist}"
            f"{revision_block}\n"
            f"Deliverables required (scaled for a {duration_days}-day campaign, ordered Day 1 -> Day {duration_days}):\n"
            f"- {counts['instagram']} punchy Instagram captions spanning all phases (short sentences, clear CTA, relevant hashtags).\n"
            f"- {counts['facebook']} Facebook ad copy variations spanning awareness to retargeting/urgency (strong hook, crisp body, clear CTA).\n"
            f"- {counts['google']} Google Ads responsive sets (headlines <=30 chars, descriptions <=90 chars; NO emojis and NO hashtags in Google Ads).\n"
            "- 1 rich Markdown `product_description` starting with `# Title` (include a space after `#`) plus `##` sections and benefit bullets (150-220 words).\n"
            f"- {counts['emails']} `marketing_emails` covering the campaign lifecycle (Welcome/Launch -> Value/Proof -> Final Call/Urgency).\n"
            "- Brief `brand_voice_notes` explaining how tone was applied.\n\n"
            "WRITING QUALITY TARGETS:\n"
            "- Average 8-12 words per sentence so Flesch Reading Ease stays >= 65.\n"
            "- Prefer simple, direct words over corporate jargon.\n"
            "- Stick STRICTLY to facts, numbers, prep times, packaging specs, and promo codes stated in the brief.\n"
            "- NEVER invent fake customer counts, testimonials, review quotes, or arbitrary scarcity limits not in the brief.\n"
            "- Avoid repeating promo codes excessively — mention the exact offer code from the brief strategically.\n"
            "- Use exact phrases from the keyword checklist naturally across headings, opening hooks, and copy."
        ),
        expected_output=(
            "A valid JSON object conforming to MarketingContentOutput with instagram_captions, "
            "facebook_ads, google_ads, product_description, marketing_emails, and brand_voice_notes."
        ),
        agent=agent,
        context=context_tasks or [],
        output_pydantic=MarketingContentOutput,
    )


def build_seo_review_task(
    agent,
    target_keywords: list[str] | None = None,
    content_text: str | None = None,
    context_tasks: list | None = None,
    approval_threshold: int = 75,
):
    """Create an SEO & content-quality audit task for the SEO Reviewer."""
    from crewai import Task

    kw_block = json.dumps(target_keywords or [])
    content_block = (
        f"\nMarketing Copy To Audit:\n{content_text}\n"
        if content_text
        else "\nAudit the complete MarketingContentOutput provided in task context.\n"
    )
    return Task(
        description=(
            "Perform a rigorous SEO and content-quality audit on the generated marketing copy.\n"
            f"Target Keywords: {kw_block}\n"
            f"Approval Threshold: seo_score >= {approval_threshold}\n"
            f"{content_block}\n"
            "Instructions:\n"
            "1. Call the `keyword_and_seo_analyzer` tool with the combined copy text and target keywords "
            "(extract the keywords from the strategist's output if not listed above).\n"
            "2. Review keyword relevance, placement in headlines/openings, readability, CTA clarity, "
            "and overall message structure.\n"
            "3. Set `audit_status` to 'approved' ONLY when seo_score >= "
            f"{approval_threshold} and there are no critical issues; otherwise set 'needs_revision'.\n"
            "4. Align all issues and recommendations strictly with the deterministic tool output — "
            "do NOT fabricate claims about missing hashtags, headings, or rankings.\n"
            "5. Clearly state in `score_basis` that this is an internal content-quality heuristic, "
            "NOT live search engine ranking data."
        ),
        expected_output=(
            "A valid JSON object conforming to SEOAuditOutput with seo_score, keyword_coverage, "
            "keyword_coverage_percent, readability_score, readability_assessment, missing_keywords, "
            "issues, recommendations, audit_status, and score_basis."
        ),
        agent=agent,
        context=context_tasks or [],
        output_pydantic=SEOAuditOutput,
    )
