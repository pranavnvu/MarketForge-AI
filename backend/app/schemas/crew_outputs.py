"""Pydantic structured output schemas for the three CrewAI agents."""

from typing import Literal

from pydantic import BaseModel, Field


class TargetAudienceSegment(BaseModel):
    segment: str = Field(..., description="Audience segment name")
    demographics: str = Field(..., description="Age, role, lifestyle, or firmographics")
    pain_points: list[str] = Field(default_factory=list, description="Key challenges solved")
    motivations: list[str] = Field(default_factory=list, description="Buying motivations")


class ChannelStrategy(BaseModel):
    channel: str = Field(..., description="Marketing channel or platform")
    role: str = Field(..., description="Strategic purpose of this channel")
    content_formats: list[str] = Field(default_factory=list)
    cadence: str = Field(..., description="Recommended posting or execution frequency")


class CampaignPhase(BaseModel):
    name: str = Field(..., description="Phase title, e.g. Tease & Awareness")
    start_day: int = Field(..., ge=1, description="First day of this phase")
    end_day: int = Field(..., ge=1, description="Last day of this phase")
    objective: str = Field(..., description="Primary goal for this phase")
    key_message: str = Field(..., description="Core message emphasized in this phase")


class CalendarDay(BaseModel):
    day: int = Field(..., ge=1, description="Day number in the campaign (1..N)")
    phase: str = Field(..., description="Matching campaign phase name")
    channel: str = Field(..., description="Primary channel/platform for this day")
    content_format: str = Field(..., description="Post, ad, email, story, reel, etc.")
    topic: str = Field(..., description="Specific content topic or hook for this day")
    cta: str = Field(default="Shop Now", description="Clear call-to-action for this day")


class CampaignStrategyOutput(BaseModel):
    """Structured output produced by Agent 1: Marketing Strategist."""

    campaign_name: str = Field(..., description="Memorable campaign title")
    campaign_duration_days: int = Field(
        default=30,
        ge=1,
        le=90,
        description="Total campaign duration in days requested by the user",
    )
    brand_positioning: str = Field(..., description="Clear positioning statement and UVP")
    target_audience: list[TargetAudienceSegment] = Field(default_factory=list)
    marketing_objectives: list[str] = Field(default_factory=list)
    marketing_channels: list[ChannelStrategy] = Field(default_factory=list)
    campaign_phases: list[CampaignPhase] = Field(
        default_factory=list,
        description="Sequential campaign phases spanning Day 1 to campaign_duration_days",
    )
    content_calendar: list[CalendarDay] = Field(
        default_factory=list,
        description="Day-by-day execution calendar spanning Day 1 to campaign_duration_days",
    )
    content_strategy: str = Field(..., description="Overall narrative, pillars, and funnel plan")
    campaign_messaging: list[str] = Field(default_factory=list, description="Core messaging pillars and hooks")
    keyword_suggestions: list[str] = Field(default_factory=list, description="Primary and secondary SEO keywords")


class GoogleAdVariation(BaseModel):
    headlines: list[str] = Field(default_factory=list, description="Short Google Ads headlines (<=30 chars)")
    descriptions: list[str] = Field(default_factory=list, description="Google Ads descriptions (<=90 chars)")


class MarketingEmail(BaseModel):
    subject_line: str
    preview_text: str
    body_markdown: str


class MarketingContentOutput(BaseModel):
    """Structured output produced by Agent 2: Marketing Copywriter."""

    instagram_captions: list[str] = Field(
        default_factory=list,
        description="Multiple engaging Instagram captions with CTAs and relevant hashtags",
    )
    facebook_ads: list[str] = Field(
        default_factory=list,
        description="Multiple conversion-focused Facebook ad copy variations",
    )
    google_ads: list[GoogleAdVariation] = Field(
        default_factory=list,
        description="Google Ads responsive headline/description sets",
    )
    product_description: str = Field(
        ...,
        description="Compelling SEO-aware product description in Markdown",
    )
    marketing_emails: list[MarketingEmail] = Field(
        default_factory=list,
        description="Conversion-focused promotional email variations",
    )
    brand_voice_notes: str = Field(
        default="",
        description="Notes on how the requested brand voice was applied",
    )


class SEOAuditOutput(BaseModel):
    """Structured output produced by Agent 3: SEO Reviewer."""

    seo_score: float = Field(
        ...,
        ge=0,
        le=100,
        description="Internally calculated content-quality score (0-100), NOT live search rankings",
    )
    keyword_coverage: dict[str, int] = Field(
        default_factory=dict,
        description="Mapping of target keywords to total occurrences across generated copy",
    )
    keyword_coverage_percent: float = Field(
        default=0.0,
        ge=0,
        le=100,
        description="Percentage of target keywords present at least once",
    )
    readability_score: float = Field(
        default=0.0,
        ge=0,
        le=100,
        description="Flesch Reading Ease estimate (higher is easier to read)",
    )
    readability_assessment: str = Field(
        ...,
        description="Summary of readability, sentence structure, and clarity",
    )
    missing_keywords: list[str] = Field(default_factory=list)
    issues: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    audit_status: Literal["approved", "needs_revision"] = Field(...)
    score_basis: str = Field(
        default="Internal content-quality heuristic based on keyword coverage, placement, structure, and readability — NOT a live search engine ranking measurement.",
    )
