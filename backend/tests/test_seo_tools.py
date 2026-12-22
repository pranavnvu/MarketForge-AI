"""Tests for deterministic SEO analysis, readability, Markdown rendering, and usage math."""

from app.agents.tools import compute_readability, compute_seo_metrics
from app.core.llm import aggregate_usage, estimate_cost
from app.crews.calendar import normalize_strategy_calendar, parse_campaign_duration_days
from app.crews.crew import render_campaign_markdown_files
from app.schemas.crew_outputs import (
    CampaignStrategyOutput,
    ChannelStrategy,
    GoogleAdVariation,
    MarketingContentOutput,
    MarketingEmail,
    SEOAuditOutput,
    TargetAudienceSegment,
)


def test_readability_scoring():
    simple = "Shop our soft hoodie today. It feels light and warm. Move freely in the city."
    res = compute_readability(simple)
    assert res["word_count"] > 10
    assert res["readability_score"] >= 60


def test_seo_metrics_detects_missing_keywords_and_disclaimer():
    copy = (
        "# Sustainable Streetwear Hoodie\n"
        "Discover our lightweight recycled cotton hoodie built for city commuters. "
        "Shop the new drop today and move in comfort."
    )
    audit = compute_seo_metrics(
        content_text=copy,
        target_keywords=["sustainable streetwear", "recycled cotton hoodie", "waterproof jacket"],
        threshold=75,
    )
    assert audit["keyword_coverage"]["sustainable streetwear"] == 1
    assert audit["keyword_coverage"]["recycled cotton hoodie"] == 1
    assert audit["keyword_coverage"]["waterproof jacket"] == 0
    assert "waterproof jacket" in audit["missing_keywords"]
    assert "NOT" in audit["score_basis"]


def test_estimate_cost_never_fabricates_missing_data():
    assert estimate_cost("openai", "gpt-4o-mini", None, 100) is None
    assert estimate_cost("openai", "unknown-future-model", 1000, 1000) is None
    assert estimate_cost("ollama", "ollama/llama3.1", 500, 500) == 0.0
    cost = estimate_cost("openai", "gpt-4o-mini", 1_000_000, 1_000_000)
    assert cost == 0.75

    agg = aggregate_usage(
        [{"input_tokens": None, "output_tokens": None}],
        provider="openai",
        model="gpt-4o-mini",
    )
    assert agg.input_tokens is None
    assert agg.output_tokens is None
    assert agg.estimated_cost is None


def test_render_campaign_markdown_files():
    strategy = CampaignStrategyOutput(
        campaign_name="UrbanWear Launch",
        brand_positioning="Eco-forward streetwear for daily movement.",
        target_audience=[
            TargetAudienceSegment(
                segment="Urban Commuters",
                demographics="Ages 20-34",
                pain_points=["Heavy layers"],
                motivations=["Comfort and style"],
            )
        ],
        marketing_objectives=["Sell 500 hoodies in 30 days"],
        marketing_channels=[
            ChannelStrategy(
                channel="Instagram",
                role="Awareness",
                content_formats=["Reels", "Carousels"],
                cadence="5x weekly",
            )
        ],
        content_strategy="Short-form lifestyle stories.",
        campaign_messaging=["Built for the city"],
        keyword_suggestions=["sustainable streetwear", "urban hoodie"],
    )
    content = MarketingContentOutput(
        instagram_captions=["Move light in our urban hoodie. Shop now! #sustainable"],
        facebook_ads=["Upgrade your commute with sustainable streetwear."],
        google_ads=[
            GoogleAdVariation(
                headlines=["Urban Hoodie Drop"],
                descriptions=["Shop sustainable streetwear engineered for comfort."],
            )
        ],
        product_description="# Urban Hoodie\nLightweight and recycled.",
        marketing_emails=[
            MarketingEmail(
                subject_line="Meet the Urban Hoodie",
                preview_text="Drop goes live today",
                body_markdown="Discover our sustainable streetwear drop.",
            )
        ],
        brand_voice_notes="Minimal and bold.",
    )
    seo = SEOAuditOutput(
        seo_score=84.0,
        keyword_coverage={"sustainable streetwear": 2, "urban hoodie": 3},
        keyword_coverage_percent=100.0,
        readability_score=74.0,
        readability_assessment="Clear and punchy.",
        missing_keywords=[],
        issues=[],
        recommendations=["Keep headlines under 30 chars."],
        audit_status="approved",
    )
    files = render_campaign_markdown_files(strategy, content, seo)
    assert set(files.keys()) == {
        "strategy.md",
        "content_calendar.md",
        "instagram_captions.md",
        "facebook_ads.md",
        "google_ads.md",
        "product_description.md",
        "marketing_emails.md",
        "seo_audit.md",
    }
    assert "UrbanWear Launch" in files["strategy.md"]
    assert "30-Day Phased Rollout" in files["strategy.md"]
    assert "Day 1" in files["content_calendar.md"]
    assert "Day 30" in files["content_calendar.md"]
    assert "Day 1" in files["instagram_captions.md"]
    assert "84.0/100" in files["seo_audit.md"]


def test_parse_duration_and_normalize_calendar():
    assert parse_campaign_duration_days("30 days") == 30
    assert parse_campaign_duration_days("14 days") == 14
    assert parse_campaign_duration_days("2 weeks") == 14
    assert parse_campaign_duration_days("1 month") == 30
    assert parse_campaign_duration_days("7") == 7

    base = CampaignStrategyOutput(
        campaign_name="Solace Launch",
        brand_positioning="15-second organic cold brew.",
        content_strategy="Problem -> Solution -> Proof -> Offer",
        campaign_messaging=["Save $4.25 per bottle", "15-second morning ritual"],
        keyword_suggestions=["cold brew concentrate", "organic iced coffee"],
    )
    norm = normalize_strategy_calendar(
        base,
        {
            "campaign_duration": "14 days",
            "preferred_platforms": ["Instagram", "Facebook", "Google Ads", "Email"],
        },
    )
    assert norm.campaign_duration_days == 14
    assert len(norm.content_calendar) == 14
    assert [d.day for d in norm.content_calendar] == list(range(1, 15))
    assert norm.campaign_phases[0].start_day == 1
    assert norm.campaign_phases[-1].end_day == 14

    norm30 = normalize_strategy_calendar(
        base,
        {
            "campaign_duration": "30 days",
            "preferred_platforms": ["Instagram", "Facebook", "Google Ads", "Email"],
        },
    )
    assert len(norm30.content_calendar) == 30
    assert norm30.content_calendar[-1].day == 30
