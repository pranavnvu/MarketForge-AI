"""REST API schemas for campaigns, tasks, files, SEO reports, chat, and usage."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class CampaignBrief(BaseModel):
    brand_name: str = Field(..., min_length=1, max_length=160)
    product_name: str = Field(..., min_length=1, max_length=200)
    product_description: str = Field(..., min_length=10, max_length=4000)
    target_audience: str = Field(..., min_length=3, max_length=1000)
    target_location: str = Field(default="Global", max_length=200)
    marketing_objectives: str = Field(..., min_length=3, max_length=1000)
    campaign_budget: str = Field(default="Not specified", max_length=120)
    preferred_platforms: list[str] = Field(
        default_factory=lambda: ["Instagram", "Facebook", "Google Ads", "Email"]
    )
    brand_tone: str = Field(default="Confident, modern, and conversion-focused", max_length=200)
    campaign_duration: str = Field(default="30 days", max_length=100)
    additional_instructions: str = Field(default="", max_length=2000)


class CampaignCreateRequest(CampaignBrief):
    campaign_name: str | None = Field(default=None, max_length=200)
    auto_generate: bool = Field(default=False)


class CampaignUpdateRequest(BaseModel):
    campaign_name: str | None = Field(default=None, min_length=1, max_length=200)
    brand_name: str | None = Field(default=None, min_length=1, max_length=160)
    campaign_brief: CampaignBrief | None = None


class CampaignResponse(BaseModel):
    id: int
    user_id: int
    campaign_name: str
    brand_name: str
    campaign_brief: dict[str, Any]
    campaign_status: str
    error_message: str | None = None
    revision_count: int = 0
    latest_seo_score: float | None = None
    file_count: int = 0
    task_count: int = 0
    created_at: datetime
    updated_at: datetime


class CampaignStatusResponse(BaseModel):
    campaign_id: int
    campaign_status: str
    revision_count: int
    error_message: str | None = None
    tasks: list["TaskResponse"] = Field(default_factory=list)
    latest_seo_score: float | None = None
    updated_at: datetime


class TaskCreateRequest(BaseModel):
    agent_name: str = Field(..., min_length=2, max_length=120)
    task_description: str = Field(..., min_length=3, max_length=2000)
    task_status: Literal["todo", "in_progress", "under_review", "completed", "failed"] = "todo"


class TaskUpdateRequest(BaseModel):
    task_status: Literal["todo", "in_progress", "under_review", "completed", "failed"] | None = None
    task_description: str | None = Field(default=None, min_length=3, max_length=2000)


class TaskResponse(BaseModel):
    id: int
    campaign_id: int
    agent_name: str
    task_description: str
    task_status: str
    task_output: str | None = None
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class CampaignFileCreateRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=200)
    file_content: str = Field(default="")
    file_type: str = Field(default="markdown", max_length=50)


class CampaignFileUpdateRequest(BaseModel):
    filename: str | None = Field(default=None, min_length=1, max_length=200)
    file_content: str = Field(...)


class CampaignFileResponse(BaseModel):
    id: int
    campaign_id: int
    campaign_name: str | None = None
    filename: str
    file_content: str
    file_type: str
    updated_at: datetime


class SEOReportResponse(BaseModel):
    id: int
    campaign_id: int
    campaign_name: str | None = None
    seo_score: float
    keyword_coverage: dict[str, Any]
    keyword_coverage_percent: float = 0.0
    readability_score: float
    readability_assessment: str
    audit_status: str
    missing_keywords: list[str]
    issues: list[str]
    recommendations: list[str]
    score_basis: str
    created_at: datetime


class ChatMessageCreateRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class ChatMessageResponse(BaseModel):
    id: int
    user_id: int
    campaign_id: int
    role: str
    message: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatExchangeResponse(BaseModel):
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
    updated_files: list[CampaignFileResponse] = Field(default_factory=list)


class UsageEntryResponse(BaseModel):
    id: int
    user_id: int
    campaign_id: int | None = None
    campaign_name: str | None = None
    provider: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    estimated_cost: float | None = None
    created_at: datetime


class TokenBalanceResponse(BaseModel):
    free_input_tokens: int
    free_output_tokens: int
    purchased_input_tokens: int
    purchased_output_tokens: int
    used_input_tokens: int
    used_output_tokens: int
    free_input_remaining: int
    free_output_remaining: int
    purchased_input_remaining: int
    purchased_output_remaining: int
    total_input_remaining: int
    total_output_remaining: int
    free_tokens_exhausted: bool
    can_generate: bool


class TokenPackResponse(BaseModel):
    id: str
    name: str
    description: str
    input_tokens: int
    output_tokens: int
    amount_cents: int
    currency: str
    unit_rate_label: str
    recommended: bool = False


class BillingTransactionResponse(BaseModel):
    id: int
    pack_id: str
    pack_name: str
    input_tokens: int
    output_tokens: int
    amount_cents: int
    currency: str
    stripe_session_id: str
    status: str
    created_at: datetime
    completed_at: datetime | None = None

    model_config = {"from_attributes": True}


class CheckoutRequest(BaseModel):
    pack_id: str = Field(..., min_length=2, max_length=50)


class CheckoutResponse(BaseModel):
    checkout_url: str
    session_id: str


class UsageSummaryResponse(BaseModel):
    total_executions: int
    total_input_tokens: int
    total_output_tokens: int
    total_estimated_cost: float | None = None
    unreported_cost_runs: int
    unreported_token_runs: int
    by_provider: list[dict[str, Any]]
    entries: list[UsageEntryResponse]
    balance: TokenBalanceResponse | None = None
    packs: list[TokenPackResponse] = Field(default_factory=list)
    transactions: list[BillingTransactionResponse] = Field(default_factory=list)
    stripe_configured: bool = False


CampaignStatusResponse.model_rebuild()
