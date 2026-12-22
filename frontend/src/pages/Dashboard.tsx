import { ArrowRight, Loader2, Plus } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { analyticsApi, campaignsApi } from "../lib/api";
import { formatDate, statusBadgeStyle } from "../lib/utils";
import type { Campaign, LLMSettings } from "../types";

export function Dashboard() {
  const { user } = useAuth();
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [llm, setLlm] = useState<LLMSettings | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([campaignsApi.list(), analyticsApi.llmSettings()])
      .then(([c, l]) => {
        setCampaigns(c);
        setLlm(l);
      })
      .catch(() => {
        // Error interceptor / empty state handles display cleanly
      })
      .finally(() => setLoading(false));
  }, []);

  const completedCount = campaigns.filter((c) => c.campaign_status === "completed").length;
  const totalFiles = campaigns.reduce((sum, c) => sum + c.file_count, 0);
  const scoredCampaigns = campaigns.filter((c) => c.latest_seo_score !== null);
  const avgSeo =
    scoredCampaigns.length > 0
      ? scoredCampaigns.reduce((s, c) => s + (c.latest_seo_score || 0), 0) / scoredCampaigns.length
      : null;

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-[var(--text-muted)] gap-2 text-sm">
        <Loader2 className="w-4 h-4 animate-spin" />
        Loading overview…
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4 pb-5 border-b border-[var(--border)]">
        <div>
          <p className="kicker mb-1.5">Overview</p>
          <h1 className="text-[2rem] leading-tight tracking-[-0.02em]">
            Good day, {user?.name?.split(" ")[0]}
          </h1>
        </div>
        <Link to="/campaigns/new" className="btn-accent">
          <Plus className="w-4 h-4" />
          New campaign brief
        </Link>
      </div>

      {llm && !llm.is_configured && (
        <div
          className="border px-4 py-3.5 rounded-[4px] flex flex-wrap items-center justify-between gap-3 text-[0.84rem]"
          style={{ background: "var(--warn-soft)", borderColor: "var(--warn-border)" }}
        >
          <div>
            <p className="font-semibold" style={{ color: "var(--warn)" }}>
              LLM provider not configured
            </p>
            <p className="text-[0.8rem] text-[var(--text-secondary)] mt-0.5">
              Configure <code className="font-mono text-[0.76rem]">OPENAI_API_KEY</code> (or
              Gemini / Ollama) in <code className="font-mono text-[0.76rem]">backend/.env</code> to
              enable live campaign generation.
            </p>
          </div>
          <Link to="/settings" className="btn-secondary !py-1.5 !text-[0.78rem]">
            Open settings
          </Link>
        </div>
      )}

      {/* Ruled Editorial Metric Ledger */}
      <div className="sheet grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-[var(--border)]">
        <div className="p-5">
          <p className="kicker">Campaigns</p>
          <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2.5">
            {campaigns.length}
          </p>
          <p className="text-[0.76rem] text-[var(--text-muted)] mt-2">
            {completedCount} completed
          </p>
        </div>
        <div className="p-5">
          <p className="kicker">Markdown Files</p>
          <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2.5">
            {totalFiles}
          </p>
          <p className="text-[0.76rem] text-[var(--text-muted)] mt-2">In workspace registry</p>
        </div>
        <div className="p-5">
          <p className="kicker">Avg Quality Score</p>
          <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2.5">
            {avgSeo !== null ? avgSeo.toFixed(1) : "—"}
          </p>
          <p className="text-[0.76rem] text-[var(--text-muted)] mt-2">
            Internal copy heuristic
          </p>
        </div>
      </div>

      {/* Recent Campaigns Ledger Table */}
      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-[1.25rem]">Recent campaigns</h2>
          <Link
            to="/campaigns"
            className="text-[0.8rem] text-[var(--text-muted)] hover:text-[var(--text)] inline-flex items-center gap-1"
          >
            All campaigns <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="sheet overflow-x-auto">
          {campaigns.length === 0 ? (
            <div className="p-12 text-center space-y-3">
              <h3 className="text-[1.15rem]">No campaigns yet</h3>
              <p className="text-[0.84rem] text-[var(--text-muted)] max-w-md mx-auto">
                Submit a brief and the Strategist, Copywriter, and SEO Reviewer will produce a full
                set of editable Markdown deliverables.
              </p>
              <div className="pt-2">
                <Link to="/campaigns/new" className="btn-primary">
                  <Plus className="w-4 h-4" />
                  Create first brief
                </Link>
              </div>
            </div>
          ) : (
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[var(--surface-inset)] border-b border-[var(--border)]">
                  <th className="kicker px-5 py-2.5">Campaign</th>
                  <th className="kicker px-5 py-2.5">Brand</th>
                  <th className="kicker px-5 py-2.5">Files</th>
                  <th className="kicker px-5 py-2.5">Quality</th>
                  <th className="kicker px-5 py-2.5">Status</th>
                  <th className="kicker px-5 py-2.5 text-right">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)] text-[0.84rem]">
                {campaigns.slice(0, 8).map((c) => (
                  <tr key={c.id} className="hover:bg-[var(--surface-muted)]/50 transition-colors">
                    <td className="px-5 py-3.5 font-medium">
                      <Link
                        to={`/workspace/${c.id}`}
                        className="text-[var(--text)] hover:text-[var(--accent)] underline-offset-4 hover:underline"
                      >
                        {c.campaign_name}
                      </Link>
                    </td>
                    <td className="px-5 py-3.5 text-[var(--text-secondary)]">{c.brand_name}</td>
                    <td className="px-5 py-3.5 font-mono text-[0.78rem] tabular-nums text-[var(--text-muted)]">
                      {c.file_count}
                    </td>
                    <td className="px-5 py-3.5 font-mono text-[0.78rem] tabular-nums text-[var(--text-secondary)]">
                      {c.latest_seo_score !== null ? `${c.latest_seo_score.toFixed(0)}/100` : "—"}
                    </td>
                    <td className="px-5 py-3.5">
                      <span className="status-chip" style={statusBadgeStyle(c.campaign_status)}>
                        {c.campaign_status.replace("_", " ")}
                      </span>
                    </td>
                    <td className="px-5 py-3.5 text-right text-[0.78rem] text-[var(--text-muted)] tabular-nums">
                      {formatDate(c.updated_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </section>
    </div>
  );
}
