"""CrewAI Flow managing campaign lifecycle, state, and controlled SEO revision loops."""

import os
from collections.abc import Callable
from typing import Any

# Ensure CrewAI runs non-interactively in backend worker threads
os.environ.setdefault("CREWAI_DISABLE_TELEMETRY", "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")

from crewai.flow.flow import Flow, listen, or_, router, start  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.core.llm import (  # noqa: E402
    aggregate_usage,
    build_crew_llm,
    build_crew_llm_with_fallback,
    LLMUsageSnapshot,
)
from app.core.logging import get_logger  # noqa: E402
from app.crews.crew import (  # noqa: E402
    render_campaign_markdown_files,
    run_copywriting_crew,
    run_seo_review_crew,
    run_strategy_crew,
)
from app.schemas.crew_outputs import (  # noqa: E402
    CampaignStrategyOutput,
    MarketingContentOutput,
    SEOAuditOutput,
)

logger = get_logger(__name__)

EventCallback = Callable[[str, dict[str, Any]], None]


class CampaignFlowState(BaseModel):
    """Typed workflow state tracked across CrewAI Flow steps."""

    brief: dict[str, Any] = Field(default_factory=dict)
    provider: str = "ollama"
    model: str = "qwen3:8b"
    max_revision_attempts: int = 3
    seo_approval_threshold: int = 75
    revision_count: int = 0
    strategy: CampaignStrategyOutput | None = None
    content: MarketingContentOutput | None = None
    seo_audit: SEOAuditOutput | None = None
    best_content: MarketingContentOutput | None = None
    best_seo_audit: SEOAuditOutput | None = None
    best_revision_pass: int = 0
    seo_history: list[dict[str, Any]] = Field(default_factory=list)
    files: dict[str, str] = Field(default_factory=dict)
    usage_records: list[dict[str, Any]] = Field(default_factory=list)
    final_status: str = "completed"


class MarketingCampaignFlow(Flow[CampaignFlowState]):
    """Stateful multi-agent marketing campaign workflow using CrewAI Flows.

    Flow Graph:
      develop_strategy -> write_initial_copy -> audit_content -> evaluate_quality
      evaluate_quality --("needs_revision", within max retries)--> revise_copy -> audit_content
      evaluate_quality --("approved" or max retries reached)--> finalize_campaign
    """

    def __init__(
        self,
        brief: dict[str, Any],
        on_event: EventCallback | None = None,
        provider: str | None = None,
        model: str | None = None,
        max_revision_attempts: int | None = None,
        seo_approval_threshold: int | None = None,
        verbose: bool | None = None,
    ) -> None:
        super().__init__()
        self._on_event = on_event or (lambda _event, _payload: None)
        self._verbose = settings.CREW_VERBOSE if verbose is None else verbose
        if provider or model:
            self._provider = (provider or settings.LLM_PROVIDER).lower()
            self._model = model or settings.model_for_provider(self._provider)
            self._llm = build_crew_llm(provider=self._provider, model=self._model)
        else:
            self._llm, self._provider, self._model = build_crew_llm_with_fallback()

        self.state.brief = brief
        self.state.provider = self._provider
        self.state.model = self._model
        self.state.max_revision_attempts = (
            settings.MAX_REVISION_ATTEMPTS
            if max_revision_attempts is None
            else max_revision_attempts
        )
        self.state.seo_approval_threshold = (
            settings.SEO_APPROVAL_THRESHOLD
            if seo_approval_threshold is None
            else seo_approval_threshold
        )

    def _emit(self, event: str, payload: dict[str, Any]) -> None:
        try:
            self._on_event(event, payload)
        except Exception as exc:
            logger.warning("Event callback failed for '%s': %s", event, exc)

    def _record_usage(self, usage: LLMUsageSnapshot) -> None:
        self.state.usage_records.append(
            {
                "provider": usage.provider,
                "model": usage.model,
                "input_tokens": usage.input_tokens,
                "output_tokens": usage.output_tokens,
                "estimated_cost": usage.estimated_cost,
            }
        )

    def _run_audit_and_emit(self) -> SEOAuditOutput:
        assert self.state.strategy is not None
        assert self.state.content is not None

        self._emit(
            "seo_started",
            {"agent": "SEO Reviewer", "revision": self.state.revision_count},
        )
        audit, usage = run_seo_review_crew(
            content=self.state.content,
            target_keywords=self.state.strategy.keyword_suggestions,
            llm=self._llm,
            provider=self.state.provider,
            model=self.state.model,
            threshold=self.state.seo_approval_threshold,
            verbose=self._verbose,
        )
        self.state.seo_audit = audit
        self.state.seo_history.append(audit.model_dump())

        # Track the highest-scoring draft so a weaker revision pass never overwrites it
        current_key = (
            audit.seo_score,
            audit.keyword_coverage_percent,
            audit.readability_score,
        )
        if self.state.best_seo_audit is None:
            is_new_best = True
        else:
            best_key = (
                self.state.best_seo_audit.seo_score,
                self.state.best_seo_audit.keyword_coverage_percent,
                self.state.best_seo_audit.readability_score,
            )
            is_new_best = current_key > best_key

        if is_new_best:
            self.state.best_content = self.state.content.model_copy(deep=True)
            self.state.best_seo_audit = audit.model_copy(deep=True)
            self.state.best_revision_pass = self.state.revision_count

        self._record_usage(usage)
        self._emit(
            "seo_completed",
            {
                "agent": "SEO Reviewer",
                "revision": self.state.revision_count,
                "is_best": is_new_best,
                "best_score": self.state.best_seo_audit.seo_score,
                "audit": audit.model_dump(),
                "usage": self.state.usage_records[-1],
            },
        )
        return audit

    def _run_revision(self) -> MarketingContentOutput:
        assert self.state.strategy is not None
        active_audit = self.state.best_seo_audit or self.state.seo_audit
        base_content = self.state.best_content or self.state.content
        assert active_audit is not None

        self.state.revision_count += 1
        target_score = float(self.state.seo_approval_threshold)
        gap_pts = max(0.0, round(target_score - active_audit.seo_score, 1))
        feedback_lines = [
            f"Best SEO Score so far: {active_audit.seo_score:.1f}/100 "
            f"(target >= {target_score:.0f}/100 — need +{gap_pts:.1f} pts).",
            f"Current Readability (Flesch): {active_audit.readability_score:.1f}/100 "
            "(target >= 65.0 — split sentences over 12 words and prefer simpler 1-2 syllable words).",
            f"Keyword Coverage: {active_audit.keyword_coverage_percent:.0f}%.",
        ]
        already_present = [
            kw for kw, count in active_audit.keyword_coverage.items() if count > 0
        ]
        if already_present:
            feedback_lines.append(
                "KEEP THESE COVERED KEYWORDS VERBATIM: " + ", ".join(already_present)
            )
        if active_audit.missing_keywords:
            feedback_lines.append(
                "MUST INSERT THESE MISSING KEYWORDS VERBATIM (place 2+ in `#`/`##` headings & opening lines): "
                + ", ".join(active_audit.missing_keywords)
            )
        if active_audit.issues:
            feedback_lines.append("Issues: " + "; ".join(active_audit.issues))
        if active_audit.recommendations:
            feedback_lines.append(
                "Recommendations: " + "; ".join(active_audit.recommendations)
            )
        revision_feedback = "\n".join(feedback_lines)

        self._emit(
            "revision_started",
            {
                "agent": "Marketing Copywriter",
                "revision": self.state.revision_count,
                "feedback": revision_feedback,
            },
        )
        revised, usage = run_copywriting_crew(
            brief=self.state.brief,
            strategy=self.state.strategy,
            llm=self._llm,
            provider=self.state.provider,
            model=self.state.model,
            revision_feedback=revision_feedback,
            previous_content=base_content,
            verbose=self._verbose,
        )
        self.state.content = revised
        self._record_usage(usage)
        self._emit(
            "copywriter_completed",
            {
                "agent": "Marketing Copywriter",
                "revision": self.state.revision_count,
                "output_summary": f"Completed revision pass #{self.state.revision_count} addressing SEO feedback.",
                "usage": self.state.usage_records[-1],
            },
        )
        return revised

    @start()
    def develop_strategy(self) -> CampaignStrategyOutput:
        """Step 1: Marketing Strategist analyzes the brief and outputs strategy."""
        self._emit("strategist_started", {"agent": "Marketing Strategist"})
        strategy, usage = run_strategy_crew(
            brief=self.state.brief,
            llm=self._llm,
            provider=self.state.provider,
            model=self.state.model,
            verbose=self._verbose,
        )
        self.state.strategy = strategy
        self._record_usage(usage)
        self._emit(
            "strategist_completed",
            {
                "agent": "Marketing Strategist",
                "campaign_name": strategy.campaign_name,
                "keyword_count": len(strategy.keyword_suggestions),
                "output_summary": (
                    f"Generated positioning, {len(strategy.target_audience)} audience segments, "
                    f"and {len(strategy.keyword_suggestions)} SEO keywords."
                ),
                "usage": self.state.usage_records[-1],
            },
        )
        return strategy

    @listen(develop_strategy)
    def write_initial_copy(self, strategy: CampaignStrategyOutput) -> MarketingContentOutput:
        """Step 2: Marketing Copywriter generates initial multi-channel assets."""
        self._emit("copywriter_started", {"agent": "Marketing Copywriter", "revision": 0})
        content, usage = run_copywriting_crew(
            brief=self.state.brief,
            strategy=strategy,
            llm=self._llm,
            provider=self.state.provider,
            model=self.state.model,
            verbose=self._verbose,
        )
        self.state.content = content
        self._record_usage(usage)
        self._emit(
            "copywriter_completed",
            {
                "agent": "Marketing Copywriter",
                "revision": 0,
                "output_summary": (
                    f"Created {len(content.instagram_captions)} Instagram captions, "
                    f"{len(content.facebook_ads)} Facebook ads, {len(content.google_ads)} Google Ad sets, "
                    f"product description, and {len(content.marketing_emails)} emails."
                ),
                "usage": self.state.usage_records[-1],
            },
        )
        return content

    @listen(or_(write_initial_copy, "re_audit"))
    def audit_content(self) -> SEOAuditOutput:
        """Step 3: SEO Reviewer audits content quality using deterministic tools."""
        return self._run_audit_and_emit()

    @router(audit_content)
    def evaluate_quality(self, audit: SEOAuditOutput) -> str:
        """Step 4: Conditional gate with strict max revision loop guard."""
        if audit.audit_status == "approved":
            return "approved"
        if self.state.revision_count < self.state.max_revision_attempts:
            return "needs_revision"
        logger.info(
            "Max revision attempts (%d) reached with SEO score %.1f; finalizing campaign.",
            self.state.max_revision_attempts,
            audit.seo_score,
        )
        return "approved"

    @listen("needs_revision")
    def revise_copy(self) -> MarketingContentOutput:
        """Step 5: Controlled Copywriter revision loop triggered by SEO audit."""
        return self._run_revision()

    @router(revise_copy)
    def route_after_revision(self) -> str:
        """Step 6: Route revised copy back to SEO Reviewer for re-evaluation."""
        return "re_audit"

    @listen("approved")
    def finalize_campaign(self) -> dict[str, Any]:
        """Step 6: Render Markdown workspace files using the highest-scoring draft."""
        assert self.state.strategy is not None
        assert self.state.content is not None
        assert self.state.seo_audit is not None

        winning_content = self.state.best_content or self.state.content
        winning_audit = self.state.best_seo_audit or self.state.seo_audit

        if winning_audit.seo_score > self.state.seo_audit.seo_score:
            logger.info(
                "Retaining best draft from pass #%d (score %.1f > final pass %.1f).",
                self.state.best_revision_pass,
                winning_audit.seo_score,
                self.state.seo_audit.seo_score,
            )

        self.state.content = winning_content
        self.state.seo_audit = winning_audit

        self.state.files = render_campaign_markdown_files(
            strategy=self.state.strategy,
            content=winning_content,
            seo_audit=winning_audit,
        )
        self.state.final_status = "completed"
        total_usage = aggregate_usage(
            self.state.usage_records, self.state.provider, self.state.model
        )
        result = {
            "campaign_name": self.state.strategy.campaign_name,
            "strategy": self.state.strategy.model_dump(),
            "content": winning_content.model_dump(),
            "seo_audit": winning_audit.model_dump(),
            "best_revision_pass": self.state.best_revision_pass,
            "seo_history": self.state.seo_history,
            "revision_count": self.state.revision_count,
            "files": self.state.files,
            "usage_records": self.state.usage_records,
            "total_usage": {
                "provider": total_usage.provider,
                "model": total_usage.model,
                "input_tokens": total_usage.input_tokens,
                "output_tokens": total_usage.output_tokens,
                "estimated_cost": total_usage.estimated_cost,
            },
            "status": self.state.final_status,
        }
        self._emit(
            "campaign_completed",
            {
                "campaign_name": self.state.strategy.campaign_name,
                "seo_score": winning_audit.seo_score,
                "audit_status": winning_audit.audit_status,
                "best_revision_pass": self.state.best_revision_pass,
                "revision_count": self.state.revision_count,
                "file_count": len(self.state.files),
            },
        )
        return result
