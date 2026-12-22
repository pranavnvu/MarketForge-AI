import { FilePlus2, FileText, Trash2 } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useToast } from "../contexts/ToastContext";
import { campaignsApi, filesApi } from "../lib/api";
import { cn, extractErrorMessage } from "../lib/utils";
import type { CampaignFile } from "../types";
import { MarkdownEditor } from "./MarkdownEditor";

interface FileRegistryProps {
  campaignId: number;
  campaignName: string;
  files: CampaignFile[];
  onFilesChange: () => void;
}

export function FileRegistry({
  campaignId,
  campaignName,
  files,
  onFilesChange,
}: FileRegistryProps) {
  const toast = useToast();
  const [selectedId, setSelectedId] = useState<number | null>(files[0]?.id ?? null);
  const [draft, setDraft] = useState<string>(files[0]?.file_content ?? "");
  const lastSavedRef = useRef<string>(files[0]?.file_content ?? "");
  const [saving, setSaving] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newFilename, setNewFilename] = useState("");
  const [confirmDeleteId, setConfirmDeleteId] = useState<number | null>(null);

  const selectedFile = files.find((f) => f.id === selectedId) ?? null;

  useEffect(() => {
    if (files.length === 0) {
      setSelectedId(null);
      setDraft("");
      lastSavedRef.current = "";
      return;
    }
    const found = files.find((f) => f.id === selectedId);
    if (!found) {
      setSelectedId(files[0].id);
      setDraft(files[0].file_content);
      lastSavedRef.current = files[0].file_content;
      return;
    }
    // Sync remote updates (from agent runs or chat revisions) when user has no unsaved local edits
    if (found.file_content !== lastSavedRef.current && draft === lastSavedRef.current) {
      setDraft(found.file_content);
      lastSavedRef.current = found.file_content;
    }
  }, [files, selectedId, draft]);

  const handleSelect = (file: CampaignFile) => {
    setSelectedId(file.id);
    setDraft(file.file_content);
    lastSavedRef.current = file.file_content;
    setConfirmDeleteId(null);
  };

  const handleSave = async () => {
    if (!selectedFile) return;
    setSaving(true);
    try {
      await filesApi.update(selectedFile.id, { file_content: draft });
      lastSavedRef.current = draft;
      toast.success(`Saved ${selectedFile.filename}`);
      onFilesChange();
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to save file."));
    } finally {
      setSaving(false);
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = newFilename.trim();
    if (!cleaned) return;
    try {
      const created = await campaignsApi.createFile(campaignId, {
        filename: cleaned,
        file_content: `# ${cleaned.replace(/\.md$/i, "").replace(/_/g, " ")}\n\n`,
      });
      setNewFilename("");
      setCreating(false);
      setSelectedId(created.id);
      setDraft(created.file_content);
      lastSavedRef.current = created.file_content;
      toast.success(`Created ${created.filename}`);
      onFilesChange();
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to create file."));
    }
  };

  const handleDelete = async (file: CampaignFile) => {
    try {
      await filesApi.remove(file.id);
      setConfirmDeleteId(null);
      toast.success(`Deleted ${file.filename}`);
      onFilesChange();
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to delete file."));
    }
  };

  const isDirty = selectedFile ? draft !== selectedFile.file_content : false;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[248px_1fr] gap-4 min-h-[540px]">
      <div className="sheet flex flex-col overflow-hidden">
        <div className="flex items-center justify-between gap-2 px-3.5 py-2.5 border-b border-[var(--border)] bg-[var(--surface-inset)]">
          <div className="min-w-0">
            <p className="text-[0.76rem] font-semibold truncate">{campaignName}</p>
            <p className="font-mono text-[0.66rem] text-[var(--text-muted)]">
              {files.length} file{files.length === 1 ? "" : "s"}
            </p>
          </div>
          <button
            type="button"
            onClick={() => setCreating((v) => !v)}
            className="btn-secondary !p-1"
            title="New Markdown file"
          >
            <FilePlus2 className="w-3.5 h-3.5" />
          </button>
        </div>

        {creating && (
          <form onSubmit={handleCreate} className="p-3 border-b border-[var(--border)] space-y-2 bg-[var(--surface)]">
            <input
              type="text"
              value={newFilename}
              onChange={(e) => setNewFilename(e.target.value)}
              placeholder="press_release.md"
              className="input-base !py-1.5 !text-[0.76rem] font-mono"
              autoFocus
            />
            <div className="flex gap-1.5">
              <button type="submit" className="btn-primary flex-1 !py-1 !text-[0.72rem]">
                Create
              </button>
              <button
                type="button"
                onClick={() => setCreating(false)}
                className="btn-secondary !py-1 !text-[0.72rem]"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        <div className="flex-1 divide-y divide-[var(--border)] overflow-y-auto">
          {files.length === 0 ? (
            <p className="text-[0.78rem] text-[var(--text-muted)] p-5 text-center leading-relaxed">
              No deliverables yet. Run the desk workflow or create a file manually.
            </p>
          ) : (
            files.map((file) => {
              const active = selectedId === file.id;
              return (
                <div
                  key={file.id}
                  className={cn(
                    "group relative px-3 py-2.5 transition-colors",
                    active ? "bg-[var(--surface-muted)]" : "hover:bg-[var(--surface-muted)]/50"
                  )}
                >
                  {active && (
                    <span
                      aria-hidden="true"
                      className="absolute left-0 top-0 bottom-0 w-[2px]"
                      style={{ backgroundColor: "var(--accent)" }}
                    />
                  )}
                  <div className="flex items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => handleSelect(file)}
                      className="flex items-center gap-2 min-w-0 flex-1 text-left cursor-pointer"
                    >
                      <FileText className="w-3.5 h-3.5 shrink-0 text-[var(--text-muted)]" />
                      <span
                        className={cn(
                          "font-mono text-[0.74rem] truncate",
                          active ? "font-medium text-[var(--text)]" : "text-[var(--text-secondary)]"
                        )}
                      >
                        {file.filename}
                      </span>
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        setConfirmDeleteId(confirmDeleteId === file.id ? null : file.id)
                      }
                      className="opacity-0 group-hover:opacity-100 text-[var(--text-muted)] hover:text-[var(--err)] transition-opacity p-0.5 cursor-pointer"
                      aria-label={`Delete ${file.filename}`}
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>

                  {confirmDeleteId === file.id && (
                    <div className="mt-2 flex items-center justify-between gap-2 pt-2 border-t border-[var(--border)]">
                      <span className="text-[0.7rem] font-medium" style={{ color: "var(--err)" }}>
                        Delete file?
                      </span>
                      <div className="flex gap-1">
                        <button
                          type="button"
                          onClick={() => handleDelete(file)}
                          className="px-2 py-0.5 rounded-[2px] text-white text-[0.68rem] font-medium"
                          style={{ background: "var(--err)" }}
                        >
                          Delete
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmDeleteId(null)}
                          className="btn-secondary !py-0.5 !px-1.5 !text-[0.68rem]"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>

      {selectedFile ? (
        <MarkdownEditor
          filename={selectedFile.filename}
          content={draft}
          dirty={isDirty}
          saving={saving}
          onChange={setDraft}
          onSave={handleSave}
        />
      ) : (
        <div className="sheet flex items-center justify-center p-12 text-center">
          <div className="space-y-2 max-w-xs">
            <p className="font-display text-[1.2rem]">No file open</p>
            <p className="text-[0.82rem] text-[var(--text-muted)]">
              Run the workflow to populate Markdown deliverables, or add a file from the left rail.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
