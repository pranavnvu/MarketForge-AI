import {
  AlertCircle,
  Download,
  FileArchive,
  Loader2,
  Play,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ChatPanel } from "../components/ChatPanel";
import { FileRegistry } from "../components/FileRegistry";
import { KanbanBoard } from "../components/KanbanBoard";
import { SEODashboard } from "../components/SEODashboard";
import { useToast } from "../contexts/ToastContext";
import { campaignsApi, createCampaignStream } from "../lib/api";
import { cn, extractErrorMessage, statusBadgeStyle } from "../lib/utils";
import type {
  Campaign,
  CampaignFile,
  CampaignTask,
  ChatMessage,
  SEOReportPayload,
} from "../types";

type TabId = "files" | "chat" | "kanban" | "seo";

export function Workspace() {
  const { campaignId } = useParams<{ campaignId: string }>();
  const navigate = useNavigate();
  const toast = useToast();

  const [campaigns, setCampaigns] = useState<Campaign[]>([]);
  const [activeId, setActiveId] = useState<number | null>(
    campaignId ? Number(campaignId) : null
  );
  const [campaign, setCampaign] = useState<Campaign | null>(null);
  const [tasks, setTasks] = useState<CampaignTask[]>([]);
  const [files, setFiles] = useState<CampaignFile[]>([]);
  const [seo, setSeo] = useState<SEOReportPayload>({ campaign_id: 0, latest: null, history: [] });
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [tab, setTab] = useState<TabId>("files");
  const [loading, setLoading] = useState(true);
  const [launching, setLaunching] = useState(false);

  useEffect(() => {
    if (campaignId) setActiveId(Number(campaignId));
  }, [campaignId]);

  useEffect(() => {
    campaignsApi
      .list()
      .then((list) => {
        setCampaigns(list);
        if (!campaignId && list.length > 0) {
          setActiveId(list[0].id);
          navigate(`/workspace/${list[0].id}`, { replace: true });
        }
        if (list.length === 0) setLoading(false);
      })
      .catch(() => {
        setLoading(false);
      });
  }, [campaignId, navigate]);

  const loadWorkspaceData = useCallback(
    async (id: number, showSpinner = false) => {
      if (showSpinner) setLoading(true);
      try {
        const [c, t, f, s, m] = await Promise.all([
          campaignsApi.get(id),
          campaignsApi.tasks(id),
          campaignsApi.files(id),
          campaignsApi.seoReport(id),
          campaignsApi.chatHistory(id),
        ]);
        setCampaign(c);
        setTasks(t);
        setFiles(f);
        setSeo(s);
        setMessages(m);
      } catch (err) {
        toast.error(extractErrorMessage(err, "Failed to load studio."));
      } finally {
        if (showSpinner) setLoading(false);
      }
    },
    [toast]
  );

  useEffect(() => {
    if (activeId) loadWorkspaceData(activeId, true);
  }, [activeId, loadWorkspaceData]);

  useEffect(() => {
    if (!activeId) return;
    const stream = createCampaignStream(activeId);
    if (!stream) return;

    stream.onmessage = (evt) => {
      try {
        const parsed = JSON.parse(evt.data);
        if (parsed.event && parsed.event !== "connected") {
          loadWorkspaceData(activeId, false);
          if (parsed.event === "campaign_completed") {
            toast.success("Campaign run completed.");
          } else if (parsed.event === "campaign_failed") {
            toast.error(`Run failed: ${parsed.data?.error || "Unknown error"}`);
          }
        }
      } catch {
        // Ignore keepalive frames
      }
    };

    return () => stream.close();
  }, [activeId, loadWorkspaceData, toast]);

  const handleGenerate = async () => {
    if (!activeId) return;
    setLaunching(true);
    try {
      await campaignsApi.generate(activeId);
      toast.info("Workflow started in background.");
      await loadWorkspaceData(activeId, false);
    } catch (err) {
      toast.error(extractErrorMessage(err, "Could not start workflow."));
    } finally {
      setLaunching(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-[var(--text-muted)] gap-2 text-sm">
        <Loader2 className="w-4 h-4 animate-spin" />
        Opening studio desk…
      </div>
    );
  }

  if (!campaign) {
    return (
      <div className="sheet p-12 text-center space-y-3">
        <h2 className="text-[1.4rem]">No campaign selected</h2>
        <p className="text-[0.84rem] text-[var(--text-muted)]">
          Create a brief to open the studio desk.
        </p>
        <Link to="/campaigns/new" className="btn-primary">
          New campaign brief
        </Link>
      </div>
    );
  }

  const isRunning = ["queued", "running", "needs_revision"].includes(campaign.campaign_status);
  const agentLogs = messages.filter((m) => m.role === "system");

  return (
    <div className="space-y-5">
      {/* Studio Masthead */}
      <div className="flex flex-wrap items-end justify-between gap-4 pb-5 border-b border-[var(--border)]">
        <div className="space-y-2 min-w-0">
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="kicker">{campaign.brand_name}</span>
            <span className="status-chip" style={statusBadgeStyle(campaign.campaign_status)}>
              {isRunning && <Loader2 className="w-3 h-3 animate-spin" />}
              {campaign.campaign_status.replace("_", " ")}
            </span>
            {campaign.revision_count > 0 && (
              <span className="font-mono text-[0.7rem] text-[var(--text-muted)]">
                rev {campaign.revision_count}
              </span>
            )}
          </div>
          <select
            value={campaign.id}
            onChange={(e) => navigate(`/workspace/${e.target.value}`)}
            aria-label="Select campaign"
            className="font-display text-[1.75rem] leading-tight bg-transparent border-0 p-0 pr-6 text-[var(--text)] focus:outline-none cursor-pointer max-w-full"
          >
            {campaigns.map((c) => (
              <option key={c.id} value={c.id} className="font-sans-ui text-sm bg-[var(--surface)] text-[var(--text)]">
                {c.campaign_name}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() =>
              campaignsApi.downloadZip(
                campaign.id,
                `${campaign.brand_name.toLowerCase().replace(/\s+/g, "-")}-campaign.zip`
              )
            }
            disabled={files.length === 0}
            className="btn-secondary !py-1.5 !text-[0.78rem]"
          >
            <FileArchive className="w-3.5 h-3.5" />
            ZIP
          </button>
          <button
            type="button"
            onClick={() =>
              campaignsApi.downloadPdf(
                campaign.id,
                `${campaign.brand_name.toLowerCase().replace(/\s+/g, "-")}-campaign.pdf`
              )
            }
            className="btn-secondary !py-1.5 !text-[0.78rem]"
          >
            <Download className="w-3.5 h-3.5" />
            PDF
          </button>
          <button
            type="button"
            onClick={handleGenerate}
            disabled={launching || isRunning}
            className="btn-accent !py-1.5 !text-[0.78rem]"
          >
            {launching || isRunning ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Play className="w-3.5 h-3.5" />
            )}
            {campaign.campaign_status === "completed" ? "Re-run desk" : "Run workflow"}
          </button>
        </div>
      </div>

      {campaign.campaign_status === "failed" && campaign.error_message && (
        <div
          className="border p-4 rounded-[4px] flex items-start gap-2.5 text-[0.8rem]"
          style={{ background: "var(--err-soft)", borderColor: "var(--err-border)" }}
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--err)" }} />
          <div>
            <p className="font-semibold" style={{ color: "var(--err)" }}>
              Previous run failed
            </p>
            <p className="text-[var(--text-secondary)] mt-0.5">{campaign.error_message}</p>
          </div>
        </div>
      )}

      {/* Editorial Underline Tabs */}
      <div className="flex flex-wrap gap-6 border-b border-[var(--border)]">
        {(
          [
            { id: "files", label: "Deliverables", count: files.length },
            { id: "chat", label: "Revision Notes", count: agentLogs.length },
            { id: "kanban", label: "Task Board", count: tasks.length },
            { id: "seo", label: "SEO Audit", count: seo.history.length },
          ] as const
        ).map(({ id, label, count }) => (
          <button
            key={id}
            type="button"
            onClick={() => setTab(id)}
            className={cn(
              "pb-2.5 text-[0.84rem] border-b-2 -mb-px flex items-center gap-2 transition-colors cursor-pointer",
              tab === id
                ? "border-[var(--accent)] text-[var(--text)] font-semibold"
                : "border-transparent text-[var(--text-muted)] hover:text-[var(--text)]"
            )}
          >
            <span>{label}</span>
            <span className="font-mono text-[0.68rem] text-[var(--text-muted)] tabular-nums">
              {count}
            </span>
          </button>
        ))}
      </div>

      {tab === "files" && (
        <FileRegistry
          campaignId={campaign.id}
          campaignName={campaign.campaign_name}
          files={files}
          onFilesChange={() => loadWorkspaceData(campaign.id, false)}
        />
      )}
      {tab === "chat" && <ChatPanel messages={agentLogs} />}
      {tab === "kanban" && <KanbanBoard tasks={tasks} />}
      {tab === "seo" && <SEODashboard latest={seo.latest} history={seo.history} />}
    </div>
  );
}
