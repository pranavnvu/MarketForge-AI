import { AlertTriangle, Check, Info } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatDateTime, statusBadgeStyle } from "../lib/utils";
import type { SEOReport } from "../types";

interface SEODashboardProps {
  latest: SEOReport | null;
  history: SEOReport[];
}

const TOOLTIP_STYLE = {
  backgroundColor: "var(--surface)",
  border: "1px solid var(--border-strong)",
  borderRadius: "4px",
  fontSize: "12px",
  color: "var(--text)",
};

export function SEODashboard({ latest, history }: SEODashboardProps) {
  if (!latest) {
    return (
      <div className="sheet p-12 text-center space-y-2">
        <h3 className="text-[1.2rem]">No SEO audits recorded yet</h3>
        <p className="text-[0.84rem] text-[var(--text-muted)] max-w-md mx-auto">
          Run the workflow to generate campaign copy and a deterministic keyword and readability
          audit.
        </p>
      </div>
    );
  }

  const keywordData = Object.entries(latest.keyword_coverage).map(([keyword, count]) => ({
    keyword: keyword.length > 24 ? `${keyword.slice(0, 24)}…` : keyword,
    fullKeyword: keyword,
    count: Number(count),
  }));

  const historyData = history.map((item, idx) => ({
    pass: `Pass ${idx + 1}`,
    score: item.seo_score,
    readability: item.readability_score,
  }));

  return (
    <div className="space-y-5">
      <div
        className="border px-4 py-3 rounded-[4px] flex items-start gap-2.5 text-[0.78rem]"
        style={{ background: "var(--surface-inset)", borderColor: "var(--border-strong)" }}
      >
        <Info className="w-4 h-4 shrink-0 mt-0.5 text-[var(--accent)]" />
        <p className="text-[var(--text-secondary)] leading-relaxed">
          <strong className="text-[var(--text)]">Methodology:</strong> {latest.score_basis}
        </p>
      </div>

      {/* Ruled KPI Strip */}
      <div className="sheet grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-[var(--border)]">
        <div className="p-5">
          <p className="kicker">Quality Score</p>
          <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2">
            {latest.seo_score.toFixed(1)}
            <span className="font-mono text-[0.78rem] text-[var(--text-muted)] ml-1">/100</span>
          </p>
          <div className="mt-3 h-1 bg-[var(--surface-muted)]">
            <div
              className="h-full"
              style={{
                width: `${Math.min(100, latest.seo_score)}%`,
                backgroundColor:
                  latest.seo_score >= 75
                    ? "var(--ok)"
                    : latest.seo_score >= 55
                      ? "var(--warn)"
                      : "var(--err)",
              }}
            />
          </div>
        </div>

        <div className="p-5 border-l lg:border-l-0 border-[var(--border)]">
          <p className="kicker">Keyword Coverage</p>
          <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2">
            {latest.keyword_coverage_percent.toFixed(0)}%
          </p>
          <p className="font-mono text-[0.72rem] text-[var(--text-muted)] mt-3 tabular-nums">
            {keywordData.filter((k) => k.count > 0).length} of {keywordData.length} matched
          </p>
        </div>

        <div className="p-5">
          <p className="kicker">Readability</p>
          <p className="font-display text-[2.25rem] leading-none tabular-nums mt-2">
            {latest.readability_score.toFixed(1)}
          </p>
          <p className="text-[0.72rem] text-[var(--text-muted)] mt-2 line-clamp-2">
            {latest.readability_assessment}
          </p>
        </div>

        <div className="p-5 border-l lg:border-l-0 border-[var(--border)] flex flex-col justify-between">
          <p className="kicker">Audit Verdict</p>
          <div className="mt-2">
            <span className="status-chip" style={statusBadgeStyle(latest.audit_status)}>
              {latest.audit_status === "approved" ? (
                <Check className="w-3 h-3" />
              ) : (
                <AlertTriangle className="w-3 h-3" />
              )}
              {latest.audit_status.replace("_", " ")}
            </span>
          </div>
          <p className="font-mono text-[0.68rem] text-[var(--text-muted)] mt-2">
            {formatDateTime(latest.created_at)}
          </p>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="sheet p-5">
          <h3 className="text-[1.05rem] mb-4">Keyword occurrences</h3>
          {keywordData.length > 0 ? (
            <div style={{ height: `${Math.max(260, keywordData.length * 28)}px` }}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={keywordData} layout="vertical" margin={{ left: 6, right: 18 }}>
                  <CartesianGrid strokeDasharray="2 4" stroke="var(--chart-grid)" />
                  <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
                  <YAxis
                    dataKey="keyword"
                    type="category"
                    interval={0}
                    width={170}
                    tick={{ fontSize: 10.5, fill: "var(--text-secondary)" }}
                  />
                  <Tooltip
                    contentStyle={TOOLTIP_STYLE}
                    cursor={{ fill: "var(--surface-muted)" }}
                    labelFormatter={(_label, payload) =>
                      payload?.[0]?.payload?.fullKeyword || _label
                    }
                  />
                  <Bar dataKey="count" fill="var(--chart-1)" radius={[0, 2, 2, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-[0.8rem] text-[var(--text-muted)]">No target keywords found.</p>
          )}
        </div>

        <div className="sheet p-5">
          <h3 className="text-[1.05rem] mb-4">Revision history</h3>
          {historyData.length > 0 ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={historyData}>
                  <CartesianGrid strokeDasharray="2 4" stroke="var(--chart-grid)" />
                  <XAxis dataKey="pass" tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "var(--text-muted)" }} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Line
                    type="monotone"
                    dataKey="score"
                    name="Quality Score"
                    stroke="var(--chart-2)"
                    strokeWidth={2}
                    dot={{ r: 3 }}
                  />
                  <Line
                    type="monotone"
                    dataKey="readability"
                    name="Readability"
                    stroke="var(--chart-3)"
                    strokeWidth={1.75}
                    strokeDasharray="4 3"
                    dot={{ r: 2.5 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-[0.8rem] text-[var(--text-muted)]">No history recorded.</p>
          )}
        </div>
      </div>

      {/* Findings */}
      <div className="sheet grid grid-cols-1 lg:grid-cols-3 divide-y lg:divide-y-0 lg:divide-x divide-[var(--border)]">
        <div className="p-5 space-y-2.5">
          <h3 className="text-[1rem]">Missing keywords</h3>
          {latest.missing_keywords.length === 0 ? (
            <p className="text-[0.8rem]" style={{ color: "var(--ok)" }}>
              All target keywords appear in the copy.
            </p>
          ) : (
            <div className="flex flex-wrap gap-1.5">
              {latest.missing_keywords.map((kw) => (
                <span
                  key={kw}
                  className="font-mono text-[0.72rem] px-2 py-0.5 rounded-[2px] border"
                  style={{
                    background: "var(--warn-soft)",
                    color: "var(--warn)",
                    borderColor: "var(--warn-border)",
                  }}
                >
                  {kw}
                </span>
              ))}
            </div>
          )}
        </div>

        <div className="p-5 space-y-2.5">
          <h3 className="text-[1rem]">Flagged issues</h3>
          {latest.issues.length === 0 ? (
            <p className="text-[0.8rem]" style={{ color: "var(--ok)" }}>
              No major issues detected.
            </p>
          ) : (
            <ul className="space-y-2 text-[0.8rem] text-[var(--text-secondary)]">
              {latest.issues.map((issue, idx) => (
                <li key={idx} className="leading-relaxed">
                  &mdash; {issue}
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="p-5 space-y-2.5">
          <h3 className="text-[1rem]">Recommended edits</h3>
          {latest.recommendations.length === 0 ? (
            <p className="text-[0.8rem] text-[var(--text-muted)]">No additional edits needed.</p>
          ) : (
            <ul className="space-y-2 text-[0.8rem] text-[var(--text-secondary)]">
              {latest.recommendations.map((rec, idx) => (
                <li key={idx} className="leading-relaxed">
                  &mdash; {rec}
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
