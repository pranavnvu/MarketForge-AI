"""Mocked CrewAI Flow verification ensuring sequential handoffs & bounded revision loop."""

from unittest.mock import MagicMock, patch

from app.core.llm import LLMUsageSnapshot
from app.schemas.crew_outputs import (
    CampaignStrategyOutput,
    ChannelStrategy,
    GoogleAdVariation,
    MarketingContentOutput,
    MarketingEmail,
    SEOAuditOutput,
    TargetAudienceSegment,
)


def test_marketing_campaign_flow_revision_loop_and_completion():
    import app.crews.flow as flow_mod

    fake_strategy = CampaignStrategyOutput(
        campaign_name="EcoDrop Launch",
        brand_positioning="Sustainable everyday activewear.",
        target_audience=[
            TargetAudienceSegment(
                segment="Runners",
                demographics="25-40",
                pain_points=["Overheating"],
                motivations=["Breathable gear"],
            )
        ],
        marketing_objectives=["Drive 300 launch orders"],
        marketing_channels=[
            ChannelStrategy(
                channel="Instagram",
                role="Discovery",
                content_formats=["Reels"],
                cadence="4x/week",
            )
        ],
        content_strategy="Short-form product storytelling.",
        campaign_messaging=["Run lighter"],
        keyword_suggestions=["eco running shirt", "breathable activewear"],
    )
    fake_content = MarketingContentOutput(
        instagram_captions=["Run lighter in our eco running shirt. Shop today!"],
        facebook_ads=["Discover breathable activewear built for daily miles."],
        google_ads=[
            GoogleAdVariation(
                headlines=["Eco Running Shirt"],
                descriptions=["Shop breathable activewear designed for city runners."],
            )
        ],
        product_description="# Eco Running Shirt\nLightweight breathable activewear.",
        marketing_emails=[
            MarketingEmail(
                subject_line="Launch Day",
                preview_text="Meet your new favorite tee",
                body_markdown="Discover our eco running shirt.",
            )
        ],
        brand_voice_notes="Energetic and crisp.",
    )
    audit_needs_revision = SEOAuditOutput(
        seo_score=62.0,
        keyword_coverage={"eco running shirt": 1, "breathable activewear": 0},
        keyword_coverage_percent=50.0,
        readability_score=68.0,
        readability_assessment="Clear.",
        missing_keywords=["breathable activewear"],
        issues=["Missing secondary keyword."],
        recommendations=["Add breathable activewear to captions."],
        audit_status="needs_revision",
    )
    audit_approved = SEOAuditOutput(
        seo_score=86.0,
        keyword_coverage={"eco running shirt": 3, "breathable activewear": 2},
        keyword_coverage_percent=100.0,
        readability_score=74.0,
        readability_assessment="Punchy.",
        missing_keywords=[],
        issues=[],
        recommendations=[],
        audit_status="approved",
    )

    events: list[str] = []
    usage = LLMUsageSnapshot(
        provider="openai",
        model="gpt-4o-mini",
        input_tokens=100,
        output_tokens=200,
        estimated_cost=0.000135,
    )

    with (
        patch.object(
            flow_mod,
            "build_crew_llm_with_fallback",
            return_value=(MagicMock(), "openai", "gpt-4o-mini"),
        ),
        patch.object(flow_mod, "run_strategy_crew", return_value=(fake_strategy, usage)),
        patch.object(
            flow_mod,
            "run_copywriting_crew",
            side_effect=[(fake_content, usage), (fake_content, usage)],
        ) as mock_copy,
        patch.object(
            flow_mod,
            "run_seo_review_crew",
            side_effect=[(audit_needs_revision, usage), (audit_approved, usage)],
        ) as mock_seo,
    ):
        flow = flow_mod.MarketingCampaignFlow(
            brief={"brand_name": "EcoRun", "product_name": "Eco Running Shirt"},
            on_event=lambda name, _data: events.append(name),
            max_revision_attempts=2,
            seo_approval_threshold=75,
        )
        result = flow.kickoff()

    assert result["status"] == "completed"
    assert result["campaign_name"] == "EcoDrop Launch"
    assert result["revision_count"] == 1
    assert mock_copy.call_count == 2  # initial draft + 1 SEO-driven revision
    assert mock_seo.call_count == 2  # initial audit + post-revision audit
    assert "strategy.md" in result["files"]
    assert "seo_audit.md" in result["files"]
    assert result["total_usage"]["input_tokens"] == 500
    assert result["total_usage"]["output_tokens"] == 1000
    assert "revision_started" in events
    assert "campaign_completed" in events


def test_marketing_campaign_flow_keeps_highest_scoring_draft():
    import app.crews.flow as flow_mod

    fake_strategy = CampaignStrategyOutput(
        campaign_name="Solace Launch",
        brand_positioning="Smooth organic cold brew concentrate.",
        target_audience=[
            TargetAudienceSegment(
                segment="Remote Workers",
                demographics="22-38",
                pain_points=["Expensive cafe iced coffee"],
                motivations=["Fast morning pour"],
            )
        ],
        marketing_objectives=["Sell 400 launch packs"],
        marketing_channels=[
            ChannelStrategy(
                channel="Instagram",
                role="Awareness",
                content_formats=["Reels"],
                cadence="5x/week",
            )
        ],
        content_strategy="Short punchy morning routines.",
        campaign_messaging=["Pour in 15 seconds"],
        keyword_suggestions=["cold brew concentrate", "low-acid iced coffee"],
    )

    def make_content(tag: str) -> MarketingContentOutput:
        return MarketingContentOutput(
            instagram_captions=[f"{tag} cold brew concentrate. Shop today!"],
            facebook_ads=[f"{tag} low-acid iced coffee."],
            google_ads=[
                GoogleAdVariation(
                    headlines=["Cold Brew Concentrate"],
                    descriptions=["Shop low-acid iced coffee today."],
                )
            ],
            product_description=f"# {tag} Cold Brew Concentrate",
            marketing_emails=[
                MarketingEmail(
                    subject_line=f"{tag} Launch",
                    preview_text="Ready in 15 seconds",
                    body_markdown=f"{tag} cold brew concentrate.",
                )
            ],
            brand_voice_notes="Warm and crisp.",
        )

    draft_pass_0 = make_content("PASS0")
    draft_pass_1 = make_content("PASS1_BEST")
    draft_pass_2 = make_content("PASS2_REGRESSED")

    audit_pass_0 = SEOAuditOutput(
        seo_score=54.0,
        keyword_coverage={"cold brew concentrate": 1, "low-acid iced coffee": 0},
        keyword_coverage_percent=50.0,
        readability_score=64.0,
        readability_assessment="Fair.",
        missing_keywords=["low-acid iced coffee"],
        issues=["Missing keyword."],
        recommendations=["Add low-acid iced coffee."],
        audit_status="needs_revision",
    )
    audit_pass_1 = SEOAuditOutput(
        seo_score=66.3,
        keyword_coverage={"cold brew concentrate": 3, "low-acid iced coffee": 2},
        keyword_coverage_percent=100.0,
        readability_score=67.0,
        readability_assessment="Good.",
        missing_keywords=[],
        issues=[],
        recommendations=[],
        audit_status="needs_revision",
    )
    audit_pass_2 = SEOAuditOutput(
        seo_score=61.1,
        keyword_coverage={"cold brew concentrate": 2, "low-acid iced coffee": 0},
        keyword_coverage_percent=50.0,
        readability_score=54.7,
        readability_assessment="Dense.",
        missing_keywords=["low-acid iced coffee"],
        issues=["Dropped keyword."],
        recommendations=["Restore low-acid iced coffee."],
        audit_status="needs_revision",
    )

    usage = LLMUsageSnapshot(
        provider="openai",
        model="gpt-4o-mini",
        input_tokens=100,
        output_tokens=200,
        estimated_cost=0.000135,
    )

    with (
        patch.object(
            flow_mod,
            "build_crew_llm_with_fallback",
            return_value=(MagicMock(), "openai", "gpt-4o-mini"),
        ),
        patch.object(flow_mod, "run_strategy_crew", return_value=(fake_strategy, usage)),
        patch.object(
            flow_mod,
            "run_copywriting_crew",
            side_effect=[
                (draft_pass_0, usage),
                (draft_pass_1, usage),
                (draft_pass_2, usage),
            ],
        ),
        patch.object(
            flow_mod,
            "run_seo_review_crew",
            side_effect=[
                (audit_pass_0, usage),
                (audit_pass_1, usage),
                (audit_pass_2, usage),
            ],
        ),
    ):
        flow = flow_mod.MarketingCampaignFlow(
            brief={"brand_name": "Solace Coffee", "product_name": "ColdBrew Concentrate"},
            max_revision_attempts=2,
            seo_approval_threshold=75,
        )
        result = flow.kickoff()

    assert result["revision_count"] == 2
    assert result["best_revision_pass"] == 1
    assert result["seo_audit"]["seo_score"] == 66.3
    assert "PASS1_BEST" in result["content"]["product_description"]
    assert "PASS1_BEST" in result["files"]["product_description.md"]
    assert "66.3/100" in result["files"]["seo_audit.md"]
    assert "PASS2_REGRESSED" not in result["files"]["product_description.md"]


def test_tuned_strategy_and_copywriting_prompts():
    from app.tasks.marketing_tasks import build_copywriting_task, build_strategy_task

    brief = {
        "brand_name": "Solace Coffee",
        "product_name": "Cold Brew Concentrate",
        "product_description": "Organic 18-hour cold brew concentrate.",
        "target_audience": "Daily iced coffee drinkers",
        "marketing_objectives": "Grow launch orders",
    }
    fake_agent = MagicMock()
    with patch("crewai.Task") as mock_task:
        build_strategy_task(fake_agent, brief)
        strat_desc = mock_task.call_args.kwargs["description"]
        assert "6 to 8" in strat_desc
        assert "2 to 3 words" in strat_desc

        build_copywriting_task(
            fake_agent,
            brief,
            target_keywords=["cold brew concentrate", "low-acid iced coffee"],
            revision_feedback="Missing: low-acid iced coffee",
        )
        copy_desc = mock_task.call_args.kwargs["description"]
        assert "EXACT-PHRASE KEYWORD CHECKLIST" in copy_desc
        assert '"cold brew concentrate"' in copy_desc
        assert '"low-acid iced coffee"' in copy_desc
        assert "Flesch Reading Ease" in copy_desc
        assert "8-12 words" in copy_desc


def test_google_ads_sanitization_and_calendar_phase_alignment():
    from app.crews.calendar import normalize_strategy_calendar
    from app.crews.crew import _clean_google_ad_line
    from app.core.logging import _RedactQueryTokenFilter
    import logging

    # Emojis and hashtags removed; length clamped cleanly
    headline = _clean_google_ad_line("☕ Organic Cold Brew Concentrate #ColdBrew", 30)
    assert "#" not in headline
    assert "☕" not in headline
    assert len(headline) <= 30

    desc = _clean_google_ad_line(
        "Smooth low-acid cold brew concentrate poured in seconds. #EcoCoffee #OrganicColdBrewConcentrate",
        90,
    )
    assert "#" not in desc
    assert len(desc) <= 90

    # Calendar day phase must stay anchored to normalized phase window even if LLM drifts
    from app.schemas.crew_outputs import CalendarDay, CampaignPhase

    strategy = CampaignStrategyOutput(
        campaign_name="Test 30D",
        campaign_duration_days=30,
        brand_positioning="Crisp coffee.",
        content_strategy="Phased rollout.",
        campaign_phases=[
            CampaignPhase(name="Tease", start_day=1, end_day=10, objective="Hook", key_message="M1"),
            CampaignPhase(name="Proof", start_day=11, end_day=20, objective="Prove", key_message="M2"),
            CampaignPhase(name="Convert", start_day=21, end_day=30, objective="Sell", key_message="M3"),
        ],
        content_calendar=[
            CalendarDay(
                day=16,
                phase="Wrong Drifted Phase",
                channel="Instagram",
                content_format="Reel",
                topic="Demo",
            )
        ],
    )
    normalized = normalize_strategy_calendar(strategy, {"campaign_duration": "30 days"})
    day16 = next(d for d in normalized.content_calendar if d.day == 16)
    assert day16.phase == "Proof"

    # Access log token filter must redact ?token=...
    filt = _RedactQueryTokenFilter()
    rec = logging.LogRecord(
        name="uvicorn.access",
        level=logging.INFO,
        pathname="",
        lineno=0,
        msg='127.0.0.1:1234 - "GET /api/campaigns/1/stream?token=%s HTTP/1.1" 200',
        args=("secret.jwt.value",),
        exc_info=None,
    )
    assert filt.filter(rec) is True
    assert "secret.jwt.value" not in rec.getMessage()
    assert "token=<REDACTED>" in rec.getMessage()
