import { ArrowUpRight, Loader2, Plus, Search, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useToast } from "../contexts/ToastContext";
import { campaignsApi } from "../lib/api";
import { extractErrorMessage, formatDate, statusBadgeStyle } from "../lib/utils";
import type { Campaign } from "../types";

export function Campaigns() {
  const toast = useToast();
  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [confirmId, setConfirmId] = useState<number | null>(null);

  useEffect(() => {
    setLoading(true);
    campaignsApi
      .list()
      .then(setCampaigns)
      .catch((err) => toast.error(extractErrorMessage(err, "Failed to load campaigns.")))
      .finally(() => setLoading(false));
  }, [toast]);

  const handleDelete = async (id: number) => {
    try {
      await campaignsApi.remove(id);
      setConfirmId(null);
      toast.success("Campaign removed.");
      setCampaigns((prev) => prev.filter((c) => c.id !== id));
    } catch (err) {
      toast.error(extractErrorMessage(err, "Could not delete campaign."));
    }
  };

  const filtered = campaigns.filter(
    (c) =>
      c.campaign_name.toLowerCase().includes(query.toLowerCase()) ||
      c.brand_name.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4 pb-5 border-b border-[var(--border)]">
        <div>
          <p className="kicker mb-1.5">Index</p>
          <h1 className="text-[2rem] leading-tight tracking-[-0.02em]">Campaigns</h1>
        </div>
        <Link to="/campaigns/new" className="btn-accent">
          <Plus className="w-4 h-4" />
          New brief
        </Link>
      </div>

      <div className="relative max-w-sm">
        <Search className="w-4 h-4 text-[var(--text-muted)] absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Filter by campaign or brand…"
          className="input-base !pl-9"
        />
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-20 text-[var(--text-muted)] gap-2 text-sm">
          <Loader2 className="w-4 h-4 animate-spin" />
          Loading campaigns…
        </div>
      ) : filtered.length === 0 ? (
        <div className="sheet p-12 text-center space-y-3">
          <h2 className="text-[1.15rem]">No campaigns found</h2>
          <p className="text-[0.84rem] text-[var(--text-muted)]">
            {query ? "Try a different filter term." : "Create your first campaign brief to begin."}
          </p>
          {!query && (
            <div className="pt-2">
              <Link to="/campaigns/new" className="btn-primary">
                <Plus className="w-4 h-4" /> Create brief
              </Link>
            </div>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filtered.map((c) => (
            <article key={c.id} className="sheet p-5 flex flex-col justify-between gap-5">
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="kicker truncate">{c.brand_name}</p>
                    <h3 className="text-[1.15rem] leading-snug mt-0.5 truncate">
                      {c.campaign_name}
                    </h3>
                  </div>
                  <span className="status-chip shrink-0" style={statusBadgeStyle(c.campaign_status)}>
                    {c.campaign_status.replace("_", " ")}
                  </span>
                </div>
                <p className="text-[0.82rem] text-[var(--text-secondary)] leading-relaxed line-clamp-2">
                  {c.campaign_brief?.product_description || "No description provided."}
                </p>
              </div>

              <div className="space-y-3 pt-3 border-t border-[var(--border)]">
                <div className="flex items-center justify-between font-mono text-[0.72rem] text-[var(--text-muted)] tabular-nums">
                  <span>
                    {c.file_count} files &middot; {c.task_count} tasks
                  </span>
                  <span>
                    {c.latest_seo_score !== null
                      ? `score ${c.latest_seo_score.toFixed(0)}`
                      : formatDate(c.created_at)}
                  </span>
                </div>

                {confirmId === c.id ? (
                  <div
                    className="flex items-center justify-between gap-2 px-3 py-2 border rounded-[3px]"
                    style={{ background: "var(--err-soft)", borderColor: "var(--err-border)" }}
                  >
                    <span className="text-[0.75rem] font-medium" style={{ color: "var(--err)" }}>
                      Delete permanently?
                    </span>
                    <div className="flex gap-1.5">
                      <button
                        type="button"
                        onClick={() => handleDelete(c.id)}
                        className="px-2.5 py-1 rounded-[3px] text-[0.72rem] font-medium text-white"
                        style={{ background: "var(--err)" }}
                      >
                        Delete
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmId(null)}
                        className="btn-secondary !py-1 !px-2 !text-[0.72rem]"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex items-center gap-2">
                    <Link
                      to={`/workspace/${c.id}`}
                      className="btn-primary flex-1 !py-1.5 !text-[0.78rem]"
                    >
                      Open studio <ArrowUpRight className="w-3.5 h-3.5" />
                    </Link>
                    <button
                      type="button"
                      onClick={() => setConfirmId(c.id)}
                      className="btn-secondary !p-1.5 text-[var(--text-muted)] hover:text-[var(--err)]"
                      aria-label={`Delete ${c.campaign_name}`}
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
