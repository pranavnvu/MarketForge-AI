"""Duration parsing, campaign phase planning, and day-by-day calendar normalization."""

import math
import re
from collections import Counter
from typing import Any

from app.schemas.crew_outputs import (
    CalendarDay,
    CampaignPhase,
    CampaignStrategyOutput,
)

# Maps platform keywords -> deliverable filename referenced in content_calendar.md
_DELIVERABLE_MAP: list[tuple[tuple[str, ...], str]] = [
    (("instagram", "ig"), "instagram_captions.md"),
    (("facebook", "fb", "meta"), "facebook_ads.md"),
    (("google", "search", "sem"), "google_ads.md"),
    (("email", "newsletter", "lifecycle"), "marketing_emails.md"),
]

_PHASE_TEMPLATES: list[tuple[str, str, str]] = [
    (
        "Tease & Problem Awareness",
        "Hook the audience around daily pain points and introduce the brand.",
        "Call out the problem clearly and preview a smarter way.",
    ),
    (
        "Solution & Product Proof",
        "Show how the product works, key ingredients/specs, and value vs alternatives.",
        "Highlight clear benefits, speed, and product quality.",
    ),
    (
        "Social Proof & Engagement",
        "Build trust with use-cases, how-tos, recipes/demos, and community moments.",
        "Show real everyday value and invite audience participation.",
    ),
    (
        "Conversion & Urgency",
        "Convert warm audiences with clear offers, reminders, and strong CTAs.",
        "Turn interest into orders before the launch window closes.",
    ),
]

_DEFAULT_FORMATS: dict[str, list[str]] = {
    "instagram": ["Reel", "Carousel", "Story Poll", "Lifestyle Post"],
    "facebook": ["Static Feed Ad", "Video Ad", "Retargeting Ad", "Comparison Ad"],
    "google": ["Responsive Search Ad", "Keyword Bid Review", "Offer Extension Ad"],
    "email": ["Welcome / Launch Email", "Story & Use-Case Email", "FAQ / Proof Email", "Last-Call Offer Email"],
}

_DEFAULT_CTAS: dict[str, str] = {
    "Tease & Problem Awareness": "Learn more & follow along",
    "Solution & Product Proof": "Discover how it works",
    "Social Proof & Engagement": "Try it & share your take",
    "Conversion & Urgency": "Shop now before launch ends",
}


def parse_campaign_duration_days(raw: Any, default: int = 30) -> int:
    """Parse user duration text (e.g. '30 days', '2 weeks', '1 month') into days (1..90)."""
    if isinstance(raw, int):
        return max(1, min(90, raw))
    if not raw or not isinstance(raw, str):
        return default

    text = raw.strip().lower()
    match = re.search(r"(\d+)\s*(day|days|d|week|weeks|wk|wks|month|months|mo|mos)?", text)
    if not match:
        return default

    value = int(match.group(1))
    unit = match.group(2) or "day"

    if unit.startswith(("week", "wk")):
        days = value * 7
    elif unit.startswith(("month", "mo")):
        days = value * 30
    else:
        days = value

    return max(1, min(90, days))


def recommended_asset_counts(duration_days: int) -> dict[str, int]:
    """Scale Copywriter deliverable counts cleanly based on campaign duration."""
    if duration_days <= 7:
        return {"instagram": 3, "facebook": 2, "google": 2, "emails": 2}
    if duration_days <= 14:
        return {"instagram": 4, "facebook": 3, "google": 2, "emails": 3}
    if duration_days <= 30:
        return {"instagram": 6, "facebook": 4, "google": 3, "emails": 4}
    return {"instagram": 8, "facebook": 4, "google": 3, "emails": 5}


def deliverable_for_channel(channel: str) -> str:
    low = channel.lower()
    for keys, filename in _DELIVERABLE_MAP:
        if any(k in low for k in keys):
            return filename
    return "product_description.md"


def _default_format_for_channel(channel: str, index: int) -> str:
    low = channel.lower()
    for key, formats in _DEFAULT_FORMATS.items():
        if key in low:
            return formats[index % len(formats)]
    return f"{channel} Post"


def build_default_phases(
    duration_days: int,
    messaging_pillars: list[str] | None = None,
) -> list[CampaignPhase]:
    """Partition Day 1..N evenly into sequential campaign phases."""
    if duration_days <= 3:
        count = 1
    elif duration_days <= 7:
        count = 2
    elif duration_days <= 13:
        count = 3
    else:
        count = 4

    # Pick balanced templates (always ending with Conversion when count >= 2)
    if count == 1:
        selected = [_PHASE_TEMPLATES[3]]
    elif count == 2:
        selected = [_PHASE_TEMPLATES[0], _PHASE_TEMPLATES[3]]
    elif count == 3:
        selected = [_PHASE_TEMPLATES[0], _PHASE_TEMPLATES[1], _PHASE_TEMPLATES[3]]
    else:
        selected = _PHASE_TEMPLATES

    phases: list[CampaignPhase] = []
    base_len = duration_days // count
    remainder = duration_days % count
    cursor = 1
    pillars = [p.strip() for p in (messaging_pillars or []) if p and p.strip()]

    for idx, (name, objective, fallback_msg) in enumerate(selected):
        length = base_len + (1 if idx < remainder else 0)
        end = min(duration_days, cursor + length - 1)
        msg = pillars[idx % len(pillars)] if pillars else fallback_msg
        phases.append(
            CampaignPhase(
                name=name,
                start_day=cursor,
                end_day=end,
                objective=objective,
                key_message=msg,
            )
        )
        cursor = end + 1

    return phases


def _phase_for_day(day: int, phases: list[CampaignPhase]) -> CampaignPhase:
    for phase in phases:
        if phase.start_day <= day <= phase.end_day:
            return phase
    return phases[-1]


def _normalize_phases(
    duration_days: int,
    llm_phases: list[CampaignPhase],
    messaging_pillars: list[str],
) -> list[CampaignPhase]:
    """Keep valid LLM phases if they cleanly cover Day 1..N; otherwise rebuild evenly."""
    valid = [
        p for p in llm_phases
        if 1 <= p.start_day <= p.end_day <= duration_days and p.name.strip()
    ]
    valid.sort(key=lambda p: p.start_day)
    if len(valid) >= 2:
        covered = set()
        for p in valid:
            covered.update(range(p.start_day, p.end_day + 1))
        if len(covered) == duration_days:
            return valid
    return build_default_phases(duration_days, messaging_pillars)


def normalize_strategy_calendar(
    strategy: CampaignStrategyOutput,
    brief: dict[str, Any],
) -> CampaignStrategyOutput:
    """Guarantee every day 1..N has a coherent phase, channel, format, topic, and CTA."""
    duration_days = parse_campaign_duration_days(brief.get("campaign_duration"))
    phases = _normalize_phases(
        duration_days,
        strategy.campaign_phases,
        strategy.campaign_messaging,
    )

    raw_platforms = brief.get("preferred_platforms")
    if isinstance(raw_platforms, list) and raw_platforms:
        channels = [str(p).strip() for p in raw_platforms if str(p).strip()]
    elif strategy.marketing_channels:
        channels = [ch.channel.strip() for ch in strategy.marketing_channels if ch.channel.strip()]
    else:
        channels = ["Instagram", "Facebook", "Google Ads", "Email"]

    # Index valid LLM-supplied calendar entries by day number
    by_day: dict[int, CalendarDay] = {}
    for entry in strategy.content_calendar:
        if 1 <= entry.day <= duration_days and entry.day not in by_day:
            phase = _phase_for_day(entry.day, phases)
            by_day[entry.day] = entry.model_copy(
                update={
                    # Always anchor phase name to the normalized Day 1..N phase window
                    "phase": phase.name,
                    "channel": entry.channel.strip() or channels[(entry.day - 1) % len(channels)],
                    "content_format": (
                        entry.content_format.strip()
                        or _default_format_for_channel(entry.channel, entry.day - 1)
                    ),
                    "topic": entry.topic.strip() or phase.key_message,
                    "cta": entry.cta.strip() or _DEFAULT_CTAS.get(phase.name, "Shop Now"),
                }
            )

    pillars = [p.strip() for p in strategy.campaign_messaging if p and p.strip()]
    keywords = [k.strip() for k in strategy.keyword_suggestions if k and k.strip()]

    full_calendar: list[CalendarDay] = []
    for day in range(1, duration_days + 1):
        if day in by_day:
            full_calendar.append(by_day[day])
            continue
        phase = _phase_for_day(day, phases)
        channel = channels[(day - 1) % len(channels)]
        fmt = _default_format_for_channel(channel, (day - 1) // max(1, len(channels)))
        if pillars:
            pillar = pillars[(day - 1) % len(pillars)]
            topic = f"{phase.name}: {pillar}"
        else:
            topic = f"{phase.name}: {phase.key_message}"
        if keywords:
            kw = keywords[(day - 1) % len(keywords)]
            if kw.lower() not in topic.lower():
                topic = f"{topic} (focus: {kw})"
        cta = _DEFAULT_CTAS.get(phase.name, "Shop Now")
        if day == duration_days:
            cta = "Final call — shop now"
        full_calendar.append(
            CalendarDay(
                day=day,
                phase=phase.name,
                channel=channel,
                content_format=fmt,
                topic=topic,
                cta=cta,
            )
        )

    return strategy.model_copy(
        update={
            "campaign_duration_days": duration_days,
            "campaign_phases": phases,
            "content_calendar": full_calendar,
        }
    )


def map_channel_days(
    strategy: CampaignStrategyOutput,
    channel_keywords: tuple[str, ...],
) -> list[CalendarDay]:
    return [
        entry
        for entry in strategy.content_calendar
        if any(k in entry.channel.lower() for k in channel_keywords)
    ]


def assign_items_to_days(
    item_count: int,
    scheduled_days: list[CalendarDay],
) -> list[list[CalendarDay]]:
    """Evenly distribute scheduled calendar days across N generated copy variations."""
    if item_count <= 0:
        return []
    buckets: list[list[CalendarDay]] = [[] for _ in range(item_count)]
    if not scheduled_days:
        return buckets
    for idx, entry in enumerate(scheduled_days):
        bucket_idx = min(item_count - 1, math.floor(idx * item_count / len(scheduled_days)))
        buckets[bucket_idx].append(entry)
    return buckets


def format_schedule_summary_for_prompt(strategy: CampaignStrategyOutput) -> str:
    """Create a concise duration & phase summary for the Copywriter prompt."""
    lines = [
        f"Campaign Duration: {strategy.campaign_duration_days} days "
        f"(Day 1 through Day {strategy.campaign_duration_days})",
        "Phases:",
    ]
    for p in strategy.campaign_phases:
        lines.append(
            f"  - Day {p.start_day}–{p.end_day} | {p.name}: {p.objective} (Key message: {p.key_message})"
        )
    counts = Counter(entry.channel for entry in strategy.content_calendar)
    if counts:
        summary = ", ".join(f"{ch}: {cnt} days" for ch, cnt in counts.items())
        lines.append(f"Scheduled Days by Channel: {summary}")
    sample_days = strategy.content_calendar[: min(12, len(strategy.content_calendar))]
    if sample_days:
        lines.append("Sample Scheduled Beats:")
        for entry in sample_days:
            lines.append(
                f"  - Day {entry.day} ({entry.phase}) | {entry.channel} {entry.content_format}: {entry.topic}"
            )
    return "\n".join(lines)


def format_day_assignment_heading(days: list[CalendarDay]) -> str:
    """Format assigned scheduled days cleanly for Markdown variation headings."""
    if not days:
        return ""
    if len(days) == 1:
        d = days[0]
        return f"Day {d.day} · {d.phase} ({d.content_format})"
    day_list = ", ".join(f"Day {d.day}" for d in days[:4])
    if len(days) > 4:
        day_list += f" +{len(days) - 4} more"
    phases = []
    for d in days:
        if d.phase not in phases:
            phases.append(d.phase)
    return f"{day_list} · {' / '.join(phases[:2])}"


def render_content_calendar_markdown(strategy: CampaignStrategyOutput) -> str:
    """Render the complete Day 1..N content calendar and accurate channel breakdown."""
    total_days = strategy.campaign_duration_days
    counts = Counter(entry.channel for entry in strategy.content_calendar)

    phase_rows = "\n".join(
        f"| Day {p.start_day}–{p.end_day} | **{p.name}** | {p.objective} | {p.key_message} |"
        for p in strategy.campaign_phases
    )
    channel_rows = "\n".join(
        f"| {ch} | {cnt} | `{deliverable_for_channel(ch)}` |"
        for ch, cnt in counts.items()
    )
    day_rows = "\n".join(
        f"| Day {d.day} | {d.phase} | {d.channel} | {d.content_format} | "
        f"{d.topic.replace('|', '/')} | `{deliverable_for_channel(d.channel)}` | {d.cta} |"
        for d in strategy.content_calendar
    )

    return (
        f"# {strategy.campaign_name} — {total_days}-Day Content Calendar\n\n"
        f"> Complete day-by-day execution plan mapped across **{total_days} days**, "
        f"**{len(strategy.campaign_phases)} campaign phases**, and "
        f"**{len(counts)} active channel(s)**. Every row links directly to the matching "
        f"deliverable file in your Workspace.\n\n"
        f"## Phase Rollout Overview\n"
        "| Window | Phase | Objective | Core Message |\n"
        "| :--- | :--- | :--- | :--- |\n"
        f"{phase_rows}\n\n"
        f"## Channel Allocation ({total_days} Days Total)\n"
        "| Channel | Scheduled Days | Deliverable File |\n"
        "| :--- | ---: | :--- |\n"
        f"{channel_rows}\n\n"
        f"## Day-by-Day Execution Plan (Day 1 – Day {total_days})\n"
        "| Day | Phase | Channel | Format | Topic / Hook | Deliverable | CTA |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n"
        f"{day_rows}\n"
    )
