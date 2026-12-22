export interface User {
  id: number;
  name: string;
  email: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface CampaignBrief {
  brand_name: string;
  product_name: string;
  product_description: string;
  target_audience: string;
  target_location: string;
  marketing_objectives: string;
  campaign_budget: string;
  preferred_platforms: string[];
  brand_tone: string;
  campaign_duration: string;
  additional_instructions: string;
}

export interface Campaign {
  id: number;
  user_id: number;
  campaign_name: string;
  brand_name: string;
  campaign_brief: Partial<CampaignBrief>;
  campaign_status: "draft" | "queued" | "running" | "needs_revision" | "completed" | "failed";
  error_message: string | null;
  revision_count: number;
  latest_seo_score: number | null;
  file_count: number;
  task_count: number;
  created_at: string;
  updated_at: string;
}

export type TaskStatus = "todo" | "in_progress" | "under_review" | "completed" | "failed";

export interface CampaignTask {
  id: number;
  campaign_id: number;
  agent_name: string;
  task_description: string;
  task_status: TaskStatus;
  task_output: string | null;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface CampaignFile {
  id: number;
  campaign_id: number;
  campaign_name?: string | null;
  filename: string;
  file_content: string;
  file_type: string;
  updated_at: string;
}

export interface SEOReport {
  id: number;
  campaign_id: number;
  campaign_name?: string | null;
  seo_score: number;
  keyword_coverage: Record<string, number>;
  keyword_coverage_percent: number;
  readability_score: number;
  readability_assessment: string;
  audit_status: "approved" | "needs_revision";
  missing_keywords: string[];
  issues: string[];
  recommendations: string[];
  score_basis: string;
  created_at: string;
}

export interface SEOReportPayload {
  campaign_id: number;
  latest: SEOReport | null;
  history: SEOReport[];
}

export interface ChatMessage {
  id: number;
  user_id: number;
  campaign_id: number;
  role: "user" | "assistant" | "system";
  message: string;
  created_at: string;
}

export interface UsageEntry {
  id: number;
  user_id: number;
  campaign_id: number | null;
  campaign_name: string | null;
  provider: string;
  model: string;
  input_tokens: number | null;
  output_tokens: number | null;
  estimated_cost: number | null;
  created_at: string;
}

export interface TokenBalance {
  free_input_tokens: number;
  free_output_tokens: number;
  purchased_input_tokens: number;
  purchased_output_tokens: number;
  used_input_tokens: number;
  used_output_tokens: number;
  free_input_remaining: number;
  free_output_remaining: number;
  purchased_input_remaining: number;
  purchased_output_remaining: number;
  total_input_remaining: number;
  total_output_remaining: number;
  free_tokens_exhausted: boolean;
  can_generate: boolean;
}

export interface TokenPack {
  id: string;
  name: string;
  description: string;
  input_tokens: number;
  output_tokens: number;
  amount_cents: number;
  currency: string;
  unit_rate_label: string;
  recommended?: boolean;
}

export interface BillingTransaction {
  id: number;
  pack_id: string;
  pack_name: string;
  input_tokens: number;
  output_tokens: number;
  amount_cents: number;
  currency: string;
  stripe_session_id: string;
  status: "pending" | "paid" | "failed";
  created_at: string;
  completed_at: string | null;
}

export interface UsageSummary {
  total_executions: number;
  total_input_tokens: number;
  total_output_tokens: number;
  total_estimated_cost: number | null;
  unreported_cost_runs: number;
  unreported_token_runs: number;
  by_provider: Array<{
    provider: string;
    executions: number;
    input_tokens: number;
    output_tokens: number;
    estimated_cost: number | null;
    has_cost_data: boolean;
  }>;
  entries: UsageEntry[];
  balance?: TokenBalance | null;
  packs?: TokenPack[];
  transactions?: BillingTransaction[];
  stripe_configured?: boolean;
}

export interface LLMSettings {
  active_provider: string;
  active_model: string;
  is_configured: boolean;
  max_revision_attempts: number;
  seo_approval_threshold: number;
  providers: Array<{
    id: string;
    name: string;
    model: string;
    configured: boolean;
    status: string;
  }>;
}
