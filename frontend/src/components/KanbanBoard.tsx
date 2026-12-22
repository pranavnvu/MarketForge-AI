import { AlertCircle, Check, Clock } from "lucide-react";
import { formatDateTime, statusBadgeStyle } from "../lib/utils";
import type { CampaignTask, TaskStatus } from "../types";

interface KanbanBoardProps {
  tasks: CampaignTask[];
}

const COLUMNS: Array<{ id: TaskStatus; label: string; dot: string }> = [
  { id: "todo", label: "To do", dot: "var(--text-muted)" },
  { id: "in_progress", label: "In progress", dot: "var(--info)" },
  { id: "under_review", label: "In review", dot: "var(--warn)" },
  { id: "completed", label: "Done", dot: "var(--ok)" },
];

export function KanbanBoard({ tasks }: KanbanBoardProps) {
  const failedTasks = tasks.filter((t) => t.task_status === "failed");

  return (
    <div className="space-y-4">
      <p className="text-[0.8rem] text-[var(--text-muted)]">
        Status syncs live with background workflow events.
      </p>

      {failedTasks.length > 0 && (
        <div
          className="border p-3.5 rounded-[4px] space-y-1.5 text-[0.8rem]"
          style={{ background: "var(--err-soft)", borderColor: "var(--err-border)" }}
        >
          <div className="flex items-center gap-2 font-semibold" style={{ color: "var(--err)" }}>
            <AlertCircle className="w-4 h-4" />
            {failedTasks.length} failed task(s)
          </div>
          {failedTasks.map((t) => (
            <p key={t.id} className="text-[var(--text-secondary)]">
              <strong className="text-[var(--text)]">{t.agent_name}:</strong>{" "}
              {t.error_message || t.task_description}
            </p>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-3.5">
        {COLUMNS.map((col) => {
          const items = tasks.filter((t) => t.task_status === col.id);
          return (
            <div key={col.id} className="sheet-flat flex flex-col min-h-[340px]">
              <div className="flex items-center justify-between px-3.5 py-2.5 border-b border-[var(--border)]">
                <span className="flex items-center gap-2 text-[0.76rem] font-semibold">
                  <span
                    className="w-2 h-2 rounded-[1px]"
                    style={{ backgroundColor: col.dot }}
                    aria-hidden="true"
                  />
                  {col.label}
                </span>
                <span className="font-mono text-[0.7rem] text-[var(--text-muted)] tabular-nums">
                  {items.length}
                </span>
              </div>

              <div className="p-2.5 space-y-2.5 flex-1">
                {items.length === 0 ? (
                  <p className="text-[0.76rem] text-[var(--text-muted)] text-center py-8">
                    Empty
                  </p>
                ) : (
                  items.map((task) => (
                    <div key={task.id} className="sheet p-3 space-y-2.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-[0.75rem] font-semibold text-[var(--text)] leading-snug">
                          {task.agent_name}
                        </span>
                        <span className="status-chip shrink-0" style={statusBadgeStyle(task.task_status)}>
                          {task.task_status.replace("_", " ")}
                        </span>
                      </div>

                      <p className="text-[0.78rem] leading-relaxed text-[var(--text-secondary)]">
                        {task.task_description}
                      </p>

                      {task.task_output && (
                        <p className="text-[0.72rem] text-[var(--text-muted)] bg-[var(--surface-inset)] border border-[var(--border)] rounded-[2px] p-2 line-clamp-3">
                          {task.task_output}
                        </p>
                      )}

                      {task.error_message && (
                        <p
                          className="text-[0.72rem] p-2 rounded-[2px] border"
                          style={{
                            color: "var(--err)",
                            background: "var(--err-soft)",
                            borderColor: "var(--err-border)",
                          }}
                        >
                          {task.error_message}
                        </p>
                      )}

                      <div className="pt-2 border-t border-[var(--border)] space-y-1.5 text-[0.68rem] text-[var(--text-muted)] font-mono">
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {formatDateTime(task.created_at)}
                        </span>
                        {task.completed_at && (
                          <span className="flex items-center gap-1" style={{ color: "var(--ok)" }}>
                            <Check className="w-3 h-3" />
                            done {formatDateTime(task.completed_at)}
                          </span>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
