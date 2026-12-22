import { Columns2, Download, Eye, PenLine, Save } from "lucide-react";
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { cn, downloadTextFile } from "../lib/utils";

interface MarkdownEditorProps {
  filename: string;
  content: string;
  dirty: boolean;
  saving: boolean;
  onChange: (value: string) => void;
  onSave: () => void;
}

type ViewMode = "edit" | "split" | "preview";

export function MarkdownEditor({
  filename,
  content,
  dirty,
  saving,
  onChange,
  onSave,
}: MarkdownEditorProps) {
  const [mode, setMode] = useState<ViewMode>("split");

  return (
    <div className="flex flex-col h-full min-h-[540px] sheet overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2 border-b border-[var(--border)] bg-[var(--surface-inset)]">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className="font-mono text-[0.76rem] font-medium truncate">{filename}</span>
          {dirty && (
            <span
              className="status-chip"
              style={{
                background: "var(--warn-soft)",
                color: "var(--warn)",
                borderColor: "var(--warn-border)",
              }}
            >
              unsaved
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-[3px] border border-[var(--border-strong)] bg-[var(--surface)] overflow-hidden">
            {(
              [
                { id: "edit", icon: PenLine, label: "Write" },
                { id: "split", icon: Columns2, label: "Split" },
                { id: "preview", icon: Eye, label: "Preview" },
              ] as const
            ).map(({ id, icon: Icon, label }) => (
              <button
                key={id}
                type="button"
                onClick={() => setMode(id)}
                className={cn(
                  "flex items-center gap-1.5 px-2.5 py-1 text-[0.74rem] font-medium transition-colors border-r last:border-r-0 border-[var(--border)] cursor-pointer",
                  mode === id
                    ? "bg-[var(--primary)] text-[var(--primary-ink)]"
                    : "text-[var(--text-muted)] hover:text-[var(--text)]"
                )}
              >
                <Icon className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">{label}</span>
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={() => downloadTextFile(filename, content)}
            className="btn-secondary !py-1 !px-2 !text-[0.74rem]"
            title="Download Markdown"
          >
            <Download className="w-3.5 h-3.5" />
          </button>

          <button
            type="button"
            onClick={onSave}
            disabled={!dirty || saving}
            className="btn-primary !py-1 !px-2.5 !text-[0.74rem]"
          >
            <Save className="w-3.5 h-3.5" />
            {saving ? "Saving…" : "Save"}
          </button>
        </div>
      </div>

      <div
        className={cn(
          "flex-1 grid min-h-0",
          mode === "split" ? "grid-cols-1 md:grid-cols-2" : "grid-cols-1"
        )}
      >
        {mode !== "preview" && (
          <textarea
            value={content}
            onChange={(e) => onChange(e.target.value)}
            spellCheck={false}
            aria-label={`Edit ${filename}`}
            className={cn(
              "w-full h-full min-h-[480px] resize-none bg-[var(--surface)] p-5 font-mono text-[0.78rem] leading-[1.7] text-[var(--text)] focus:outline-none",
              mode === "split" && "border-b md:border-b-0 md:border-r border-[var(--border)]"
            )}
            placeholder="Write campaign Markdown…"
          />
        )}
        {mode !== "edit" && (
          <div className="h-full min-h-[480px] overflow-y-auto px-7 py-6 md-preview bg-[var(--surface)]">
            {content.trim() ? (
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{content}</ReactMarkdown>
            ) : (
              <p className="text-[0.84rem] text-[var(--text-muted)] italic">Empty document.</p>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
