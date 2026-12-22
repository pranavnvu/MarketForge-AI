import {
  AlertCircle,
  CheckCircle2,
  ClipboardCheck,
  Compass,
  PenTool,
  Play,
  RotateCcw,
} from "lucide-react";
import { useMemo } from "react";
import { formatDateTime } from "../lib/utils";
import type { ChatMessage } from "../types";

interface ChatPanelProps {
  messages: ChatMessage[];
}

interface LogEntryMeta {
  label: string;
  tone: "ok" | "warn" | "err" | "info" | "neutral";
  Icon: typeof Play;
}

interface WorkflowRun {
  runNumber: number;
  startedAt: string;
  entries: ChatMessage[];
  status: "completed" | "failed" | "running";
}

function classifyLog(message: string): LogEntryMeta {
  const lower = message.toLowerCase();

  if (lower.startsWith("multi-agent workflow started")) {
    return { label: "Workflow", tone: "info", Icon: Play };
  }
  if (lower.startsWith("workflow failed")) {
    return { label: "Error", tone: "err", Icon: AlertCircle };
  }
  if (lower.startsWith("campaign completed")) {
    return { label: "Completed", tone: "ok", Icon: CheckCircle2 };
  }
  if (lower.startsWith("marketing strategist")) {
    return {
      label: "Marketing Strategist",
      tone: lower.includes("completed") ? "ok" : "info",
      Icon: Compass,
    };
  }
  if (lower.includes("requested revision pass")) {
    return { label: "Revision Loop", tone: "warn", Icon: RotateCcw };
  }
  if (lower.startsWith("marketing copywriter")) {
    return {
      label: "Marketing Copywriter",
      tone: lower.includes("finished") || lower.includes("completed") ? "ok" : "info",
      Icon: PenTool,
    };
  }
  if (lower.startsWith("seo reviewer")) {
    const approved = lower.includes("approved");
    return {
      label: "SEO Reviewer",
      tone: approved ? "ok" : lower.includes("needs_revision") ? "warn" : "info",
      Icon: ClipboardCheck,
    };
  }
  if (lower.startsWith("kept highest-scoring draft")) {
    return { label: "Best Draft Retained", tone: "ok", Icon: CheckCircle2 };
  }
  return { label: "System", tone: "neutral", Icon: Play };
}

function toneStyles(tone: LogEntryMeta["tone"]): {
  bg: string;
  fg: string;
  border: string;
  dot: string;
} {
  switch (tone) {
    case "ok":
      return {
        bg: "var(--ok-soft)",
        fg: "var(--ok)",
        border: "var(--ok-border)",
        dot: "var(--ok)",
      };
    case "warn":
      return {
        bg: "var(--warn-soft)",
        fg: "var(--warn)",
        border: "var(--warn-border)",
        dot: "var(--warn)",
      };
    case "err":
      return {
        bg: "var(--err-soft)",
        fg: "var(--err)",
        border: "var(--err-border)",
        dot: "var(--err)",
      };
    case "info":
      return {
        bg: "var(--info-soft)",
        fg: "var(--info)",
        border: "var(--info-border)",
        dot: "var(--info)",
      };
    default:
      return {
        bg: "var(--surface-inset)",
        fg: "var(--text-secondary)",
        border: "var(--border)",
        dot: "var(--text-muted)",
      };
  }
}

export function ChatPanel({ messages }: ChatPanelProps) {
  const runs = useMemo<WorkflowRun[]>(() => {
    const systemLogs = messages.filter((m) => m.role === "system");
    if (systemLogs.length === 0) return [];

    const grouped: WorkflowRun[] = [];
    let current: WorkflowRun | null = null;

    for (const entry of systemLogs) {
      const isRunStart = entry.message.toLowerCase().startsWith("multi-agent workflow started");
      if (isRunStart || current === null) {
        current = {
          runNumber: grouped.length + 1,
          startedAt: entry.created_at,
          entries: [],
          status: "running",
        };
        grouped.push(current);
      }
      current.entries.push(entry);

      const lower = entry.message.toLowerCase();
      if (lower.startsWith("campaign completed")) {
        current.status = "completed";
      } else if (lower.startsWith("workflow failed")) {
        current.status = "failed";
      }
    }

    return grouped;
  }, [messages]);

  const totalEntries = useMemo(
    () => messages.filter((m) => m.role === "system").length,
    [messages]
  );

  return (
    <div className="sheet flex flex-col min-h-[460px] overflow-hidden">
      <div className="px-5 py-3 border-b border-[var(--border)] bg-[var(--surface-inset)] flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="text-[0.84rem] font-semibold">Agent execution sequence</span>
          <span className="font-mono text-[0.68rem] px-1.5 py-0.5 rounded-[3px] border border-[var(--border)] bg-[var(--surface)] text-[var(--text-muted)] tabular-nums">
            {totalEntries} event{totalEntries === 1 ? "" : "s"}
          </span>
        </div>
        <span className="font-mono text-[0.68rem] text-[var(--text-muted)]">
          Read-only live workflow log &middot; {runs.length} run{runs.length === 1 ? "" : "s"}
        </span>
      </div>

      {runs.length === 0 ? (
        <div className="flex-1 flex flex-col items-center justify-center text-center p-12 space-y-2.5">
          <h3 className="text-[1.2rem]">No agent logs yet</h3>
          <p className="text-[0.84rem] text-[var(--text-muted)] max-w-md">
            Start or re-run the workflow to view each step from the Marketing Strategist,
            Marketing Copywriter, and SEO Reviewer in exact execution order.
          </p>
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto divide-y divide-[var(--border)]">
          {runs.map((run) => {
            const runTone =
              run.status === "completed" ? "ok" : run.status === "failed" ? "err" : "info";
            const runColors = toneStyles(runTone);

            return (
              <section key={`${run.runNumber}-${run.startedAt}`} className="p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <span className="kicker">Run #{run.runNumber}</span>
                    <span
                      className="status-chip"
                      style={{
                        background: runColors.bg,
                        color: runColors.fg,
                        borderColor: runColors.border,
                      }}
                    >
                      {run.status}
                    </span>
                  </div>
                  <span className="font-mono text-[0.7rem] text-[var(--text-muted)] tabular-nums">
                    Started {formatDateTime(run.startedAt)}
                  </span>
                </div>

                <ol className="relative space-y-0">
                  {run.entries.map((entry, idx) => {
                    const meta = classifyLog(entry.message);
                    const colors = toneStyles(meta.tone);
                    const isLast = idx === run.entries.length - 1;
                    const stepNum = String(idx + 1).padStart(2, "0");
                    const Icon = meta.Icon;

                    return (
                      <li key={entry.id} className="relative flex gap-3.5 pb-4 last:pb-0">
                        {!isLast && (
                          <span
                            aria-hidden="true"
                            className="absolute left-[13px] top-7 bottom-0 w-px bg-[var(--border-strong)]"
                          />
                        )}
                        <span
                          aria-hidden="true"
                          className="relative z-10 mt-0.5 w-7 h-7 rounded-[4px] border flex items-center justify-center shrink-0"
                          style={{
                            background: colors.bg,
                            color: colors.fg,
                            borderColor: colors.border,
                          }}
                        >
                          <Icon className="w-3.5 h-3.5" />
                        </span>

                        <div className="flex-1 min-w-0 pt-0.5 space-y-1">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex items-center gap-2 min-w-0">
                              <span className="font-mono text-[0.68rem] text-[var(--text-muted)] tabular-nums">
                                {stepNum}
                              </span>
                              <span
                                className="font-mono text-[0.68rem] font-medium px-1.5 py-0.5 rounded-[2px] border"
                                style={{
                                  background: colors.bg,
                                  color: colors.fg,
                                  borderColor: colors.border,
                                }}
                              >
                                {meta.label}
                              </span>
                            </div>
                            <span className="font-mono text-[0.68rem] text-[var(--text-muted)] tabular-nums shrink-0">
                              {formatDateTime(entry.created_at)}
                            </span>
                          </div>
                          <p className="text-[0.83rem] leading-relaxed text-[var(--text)]">
                            {entry.message}
                          </p>
                        </div>
                      </li>
                    );
                  })}
                </ol>
              </section>
            );
          })}
        </div>
      )}
    </div>
  );
}
