import { Info, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useToast } from "../contexts/ToastContext";
import { analyticsApi } from "../lib/api";
import { extractErrorMessage, formatDateTime, statusBadgeStyle } from "../lib/utils";
import type { SEOReport } from "../types";

const TOOLTIP_STYLE = {
  backgroundColor: "var(--surface)",
  border: "1px solid var(--border-strong)",
  borderRadius: "4px",
  fontSize: "12px",
  color: "var(--text)",
};

export function SEOAnalytics() {
  const toast = useToast();
  const [reports, setReports] = useState<SEOReport[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsApi
      .seoReports()
      .then(setReports)
      .catch((err) => toast.error(extractErrorMessage(err, "Failed to load SEO audits.")))
      .finally(() => setLoading(false));
  }, [toast]);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-[var(--text-muted)] gap-2 text-sm">
        <Loader2 className="w-4 h-4 animate-spin" />
        Loading audits…
      </div>
    );
  }

  const passCounts: Record<number, number> = {};
  const chartData = [...reports]
    .reverse()
    .map((r) => {
      const passNum = (passCounts[r.campaign_id] || 0) + 1;
      passCounts[r.campaign_id] = passNum;
      const baseName = r.campaign_name || `Campaign ${r.campaign_id}`;
      const shortBase = baseName.length > 14 ? `${baseName.slice(0, 14).trim()}…` : baseName;
      return {
        name: `${shortBase} #${passNum}`,
        fullLabel: `${baseName} — Pass #${passNum}`,
        score: r.seo_score,
        readability: r.readability_score,
      };
    })
    .slice(-12);

  const avgScore =
    reports.length > 0
      ? reports.reduce((sum, r) => sum + r.seo_score, 0) / reports.length
      : null;
  const approvedRate =
    reports.length > 0
      ? (reports.filter((r) => r.audit_status === "approved").length / reports.length) * 100
      : null;

  return (
    <div className="space-y-6">
      <div className="pb-5 border-b border-[var(--border)]">
        <p className="kicker mb-1.5">Quality Control</p>
        <h1 className="text-[2rem] leading-tight tracking-[-0.02em]">SEO audits</h1>
      </div>

      <div
        className="border px-4 py-3 rounded-[4px] flex items-start gap-2.5 text-[0.78rem]"
        style={{ background: "var(--surface-inset)", borderColor: "var(--border-strong)" }}
      >
        <Info className="w-4 h-4 text-[var(--accent)] shrink-0 mt-0.5" />
        <p className="text-[var(--text-secondary)]">
          Scores reflect <strong className="text-[var(--text)]">internal content-quality heuristics</strong>{" "}
          (keyword coverage, placement, structure, and Flesch Reading Ease) —{" "}
          <strong className="text-[var(--text)]">not</strong> live search engine rankings.
        </p>
      </div>

      {reports.length === 0 ? (
        <div className="sheet p-12 text-center space-y-2">
          <h2 className="text-[1.15rem]">No audits recorded yet</h2>
          <p className="text-[0.84rem] text-[var(--text-muted)]">
            Run a campaign to generate copy quality diagnostics.
          </p>
        </div>
      ) : (
        <>
          <div className="sheet grid grid-cols-1 sm:grid-cols-3 divide-y sm:divide-y-0 sm:divide-x divide-[var(--border)]">
            <div className="p-5">
              <p className="kicker">Total Audits</p>
              <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2.5">
                {reports.length}
              </p>
            </div>
            <div className="p-5">
              <p className="kicker">Mean Quality Score</p>
              <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2.5">
                {avgScore?.toFixed(1)}
                <span className="font-mono text-[0.78rem] text-[var(--text-muted)] ml-1">/100</span>
              </p>
            </div>
            <div className="p-5">
              <p className="kicker">Approval Rate</p>
              <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2.5">
                {approvedRate?.toFixed(0)}%
              </p>
            </div>
          </div>

          <div className="sheet p-5">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <h2 className="text-[1.1rem]">Audit comparison</h2>
              <div className="flex items-center gap-4 text-[0.75rem] text-[var(--text-secondary)]">
                <span className="inline-flex items-center gap-1.5">
                  <span
                    className="w-2.5 h-2.5 rounded-[1px] inline-block"
                    style={{ backgroundColor: "var(--chart-1)" }}
                    aria-hidden="true"
                  />
                  Quality Score
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span
                    className="w-2.5 h-2.5 rounded-[1px] inline-block"
                    style={{ backgroundColor: "var(--chart-2)" }}
                    aria-hidden="true"
                  />
                  Readability (Flesch)
                </span>
              </div>
            </div>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData} margin={{ bottom: 6 }}>
                  <CartesianGrid strokeDasharray="2 4" stroke="var(--chart-grid)" />
                  <XAxis
                    dataKey="name"
                    interval={0}
                    tick={{ fontSize: 10.5, fill: "var(--text-muted)" }}
                  />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
                  <Tooltip
                    contentStyle={TOOLTIP_STYLE}
                    cursor={{ fill: "var(--surface-muted)" }}
                    labelFormatter={(_label, payload) =>
                      payload?.[0]?.payload?.fullLabel || _label
                    }
                  />
                  <Bar dataKey="score" name="Quality Score" fill="var(--chart-1)" radius={[2, 2, 0, 0]} />
                  <Bar dataKey="readability" name="Readability (Flesch)" fill="var(--chart-2)" radius={[2, 2, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="sheet overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[var(--surface-inset)] border-b border-[var(--border)]">
                  <th className="kicker px-5 py-2.5">Campaign</th>
                  <th className="kicker px-5 py-2.5 text-right">Quality</th>
                  <th className="kicker px-5 py-2.5 text-right">Coverage</th>
                  <th className="kicker px-5 py-2.5 text-right">Flesch</th>
                  <th className="kicker px-5 py-2.5">Status</th>
                  <th className="kicker px-5 py-2.5 text-right">Audited</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)] text-[0.82rem]">
                {reports.map((r) => (
                  <tr key={r.id} className="hover:bg-[var(--surface-muted)]/50">
                    <td className="px-5 py-3 font-medium">
                      <Link
                        to={`/workspace/${r.campaign_id}`}
                        className="text-[var(--text)] hover:text-[var(--accent)] hover:underline underline-offset-4"
                      >
                        {r.campaign_name || `Campaign #${r.campaign_id}`}
                      </Link>
                    </td>
                    <td className="px-5 py-3 text-right font-mono text-[0.76rem] tabular-nums">
                      {r.seo_score.toFixed(1)}
                    </td>
                    <td className="px-5 py-3 text-right font-mono text-[0.76rem] tabular-nums text-[var(--text-muted)]">
                      {r.keyword_coverage_percent.toFixed(0)}%
                    </td>
                    <td className="px-5 py-3 text-right font-mono text-[0.76rem] tabular-nums text-[var(--text-muted)]">
                      {r.readability_score.toFixed(1)}
                    </td>
                    <td className="px-5 py-3">
                      <span className="status-chip" style={statusBadgeStyle(r.audit_status)}>
                        {r.audit_status.replace("_", " ")}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-right text-[0.76rem] text-[var(--text-muted)] tabular-nums">
                      {formatDateTime(r.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
