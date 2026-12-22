import {
  ArrowRight,
  ArrowUpRight,
  Check,
  FileText,
  Lock,
  Moon,
  RotateCcw,
  Sun,
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../contexts/AuthContext";
import { useTheme } from "../contexts/ThemeContext";
import { cn } from "../lib/utils";

type SpecimenTab = "strategy" | "instagram" | "google" | "seo";

const SPECIMEN_TABS: Array<{ id: SpecimenTab; file: string; badge: string }> = [
  { id: "strategy", file: "strategy.md", badge: "Stage 01" },
  { id: "instagram", file: "instagram_captions.md", badge: "Stage 02" },
  { id: "google", file: "google_ads.md", badge: "Stage 02" },
  { id: "seo", file: "seo_audit.md", badge: "Stage 03" },
];

const KEYWORD_BARS = [
  { label: "recycled cotton hoodie", count: 5, pct: 100 },
  { label: "commuter streetwear", count: 4, pct: 80 },
  { label: "lightweight hoodie", count: 3, pct: 60 },
  { label: "sustainable basics", count: 3, pct: 60 },
  { label: "everyday travel layer", count: 2, pct: 40 },
];

const STAGES = [
  {
    num: "01",
    role: "Marketing Strategist",
    file: "strategy.md",
    time: "step 01",
    desc: "Dissects the product brief into brand positioning, target segments, channel cadence, core messaging pillars, and a prioritized keyword list.",
    bullets: ["Brand positioning statement", "2–3 buyer segments", "8–12 SEO keywords"],
  },
  {
    num: "02",
    role: "Marketing Copywriter",
    file: "instagram · facebook · google · email",
    time: "step 02",
    desc: "Reads the approved strategy as direct task context and writes channel-ready variations matched strictly to your requested brand voice.",
    bullets: ["Character-capped ad copy", "Multiple variations", "Revises from SEO notes"],
  },
  {
    num: "03",
    role: "SEO Reviewer",
    file: "seo_audit.md",
    time: "quality gate",
    desc: "Scores keyword coverage, opening placement, CTA presence, and Flesch readability deterministically — sending targeted edits back if below threshold.",
    bullets: ["Bounded revision loop", "Missing keyword flags", "No fake ranking claims"],
  },
];

const FEATURES = [
  {
    idx: "A",
    title: "Live Markdown Studio",
    desc: "Every run writes plain Markdown files to your campaign folder. Edit in split preview, add files manually, revise via notes, or download cleanly.",
  },
  {
    idx: "B",
    title: "Task Board Synced via SSE",
    desc: "Background workers stream real execution events to To Do, In Progress, In Review, and Done columns — with timestamps and error logs.",
  },
  {
    idx: "C",
    title: "Honest Token Ledger",
    desc: "Tracks real provider tokens and estimated API cost per execution. When a provider omits usage metadata, the ledger records it plainly.",
  },
  {
    idx: "D",
    title: "PDF & ZIP Exports",
    desc: "Hand off a formatted ReportLab campaign PDF to stakeholders or download the entire Markdown directory as a ready-to-share archive.",
  },
];

const DELIVERABLES = [
  { file: "strategy.md", channel: "Strategy", note: "Positioning, personas, channel table, keyword framework" },
  { file: "instagram_captions.md", channel: "Social", note: "Scroll-stopping launch captions with CTAs and tags" },
  { file: "facebook_ads.md", channel: "Paid Social", note: "Direct-response ad variations built around pain points" },
  { file: "google_ads.md", channel: "Paid Search", note: "Responsive headlines (<=30 chars) & descriptions (<=90)" },
  { file: "product_description.md", channel: "Web Copy", note: "Structured Markdown product page & brand voice notes" },
  { file: "marketing_emails.md", channel: "Lifecycle", note: "Subject lines, preview text, and launch email body" },
  { file: "seo_audit.md", channel: "QA Audit", note: "Keyword matrix, Flesch score, flagged issues, edits" },
];

export function Landing() {
  const { user } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [activeTab, setActiveTab] = useState<SpecimenTab>("seo");

  return (
    <div className="min-h-screen bg-[var(--bg)] text-[var(--text)] relative overflow-x-clip">
      {/* Masthead */}
      <header className="sticky top-0 z-30 border-b border-[var(--border)] bg-[var(--bg)]/88 backdrop-blur-md">
        <div className="max-w-[1220px] mx-auto h-16 px-6 flex items-center justify-between gap-4">
          <Link to="/" className="shrink-0">
            <BrandMark />
          </Link>

          <nav className="hidden md:flex items-center gap-7 text-[0.82rem] text-[var(--text-secondary)]">
            <a href="#workflow" className="hover:text-[var(--text)] transition-colors">
              Workflow
            </a>
            <a href="#deliverables" className="hover:text-[var(--text)] transition-colors">
              Deliverables
            </a>
            <a href="#capabilities" className="hover:text-[var(--text)] transition-colors">
              Studio
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleTheme}
              className="btn-secondary !p-2"
              aria-label={theme === "dark" ? "Switch to Paper light theme" : "Switch to Charcoal dark theme"}
              title={theme === "dark" ? "Paper (light)" : "Charcoal (dark)"}
            >
              {theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            </button>
            {user ? (
              <Link to="/dashboard" className="btn-primary">
                Open Desk <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="hidden sm:inline-flex px-3 py-1.5 text-[0.83rem] font-medium text-[var(--text-secondary)] hover:text-[var(--text)] transition-colors"
                >
                  Sign in
                </Link>
                <Link to="/register" className="btn-primary">
                  Create account
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main>
        {/* Hero Section with Drafting Grid + Warm Desk Lamp Wash */}
        <section className="relative border-b border-[var(--border)]">
          <div className="hero-grid pointer-events-none absolute inset-0" aria-hidden="true" />
          <div className="hero-lamp pointer-events-none absolute inset-0" aria-hidden="true" />

          <div className="relative max-w-[1220px] mx-auto px-6 pt-16 pb-20 lg:pt-24 lg:pb-28">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 lg:gap-10 items-center">
              {/* Left Copy Column */}
              <div className="lg:col-span-6 space-y-6 animate-rise">
                <div className="inline-flex items-center gap-2.5">
                  <span
                    className="w-5 h-[1.5px]"
                    style={{ backgroundColor: "var(--accent)" }}
                    aria-hidden="true"
                  />
                  <span className="kicker">Multi-Agent Campaign Desk</span>
                </div>

                <h1 className="text-[clamp(2.65rem,5vw,4.35rem)] leading-[1.03] font-normal tracking-[-0.028em]">
                  One campaign brief in.{" "}
                  <em className="italic font-normal text-[var(--accent)]">An audited</em> marketing
                  deck out.
                </h1>

                <p className="text-[1.02rem] leading-[1.68] text-[var(--text-secondary)] max-w-[50ch]">
                  MarketForge coordinates three specialized CrewAI agents — Strategy, Copywriting,
                  and SEO Review — then delivers editable Markdown files, a live task board, and an
                  honest quality audit you approve before anything ships.
                </p>

                <div className="flex flex-wrap items-center gap-3 pt-2">
                  <Link
                    to={user ? "/campaigns/new" : "/register"}
                    className="btn-accent !px-5 !py-2.5 !text-[0.88rem]"
                  >
                    Start a campaign brief
                    <ArrowRight className="w-4 h-4" />
                  </Link>
                  <Link
                    to={user ? "/workspace" : "/login"}
                    className="btn-secondary !px-5 !py-2.5 !text-[0.88rem]"
                  >
                    {user ? "Open studio desk" : "Sign in to desk"}
                  </Link>
                </div>

                <div className="pt-5 border-t border-[var(--border)] flex flex-wrap gap-x-8 gap-y-2 text-[0.76rem] text-[var(--text-muted)]">
                  <span className="inline-flex items-center gap-1.5">
                    <Check className="w-3.5 h-3.5" style={{ color: "var(--ok)" }} />
                    7 editable Markdown files
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <Check className="w-3.5 h-3.5" style={{ color: "var(--ok)" }} />
                    Bounded SEO revision loop
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <Lock className="w-3.5 h-3.5 text-[var(--text-muted)]" />
                    Per-user isolated workspace
                  </span>
                </div>
              </div>

              {/* Right Interactive Studio Specimen */}
              <div className="lg:col-span-6 animate-rise-delay-1">
                <div className="specimen-frame overflow-hidden">
                  <div className="flex items-center justify-between px-4 py-2.5 border-b border-[var(--border)] bg-[var(--surface-inset)]">
                    <div className="flex items-center gap-2">
                      <span className="w-2.5 h-2.5 rounded-full border border-[var(--border-strong)]" />
                      <span className="w-2.5 h-2.5 rounded-full border border-[var(--border-strong)]" />
                      <span className="w-2.5 h-2.5 rounded-full border border-[var(--border-strong)]" />
                      <span className="ml-2 font-mono text-[0.7rem] text-[var(--text-secondary)]">
                        urbanwear / aeroflex-launch
                      </span>
                    </div>
                    <span
                      className="status-chip"
                      style={{
                        background: "var(--ok-soft)",
                        color: "var(--ok)",
                        borderColor: "var(--ok-border)",
                      }}
                    >
                      approved · rev 1
                    </span>
                  </div>

                  <div
                    role="tablist"
                    aria-label="Preview generated campaign files"
                    className="flex overflow-x-auto border-b border-[var(--border)] bg-[var(--surface-inset)]/60"
                  >
                    {SPECIMEN_TABS.map((t) => {
                      const active = activeTab === t.id;
                      return (
                        <button
                          key={t.id}
                          role="tab"
                          type="button"
                          aria-selected={active}
                          onClick={() => setActiveTab(t.id)}
                          className={cn(
                            "relative px-3.5 py-2.5 font-mono text-[0.71rem] whitespace-nowrap transition-colors border-r border-[var(--border)] cursor-pointer flex items-center gap-1.5",
                            active
                              ? "bg-[var(--surface)] text-[var(--text)] font-medium"
                              : "text-[var(--text-muted)] hover:text-[var(--text)]"
                          )}
                        >
                          <FileText className="w-3 h-3 opacity-70" />
                          {t.file}
                          {active && (
                            <span
                              aria-hidden="true"
                              className="absolute bottom-0 left-0 right-0 h-[2px]"
                              style={{ backgroundColor: "var(--accent)" }}
                            />
                          )}
                        </button>
                      );
                    })}
                  </div>

                  <div className="p-5 sm:p-6 min-h-[340px] flex flex-col justify-between bg-[var(--surface)]">
                    {activeTab === "seo" && (
                      <div className="space-y-5">
                        <div className="grid grid-cols-3 gap-4 pb-4 border-b border-[var(--border)]">
                          <div>
                            <p className="kicker">Quality Score</p>
                            <p className="font-display text-[2.1rem] leading-none tabular-nums mt-2">
                              86.4
                              <span className="font-mono text-[0.72rem] text-[var(--text-muted)] ml-1">
                                /100
                              </span>
                            </p>
                          </div>
                          <div>
                            <p className="kicker">Keywords</p>
                            <p className="font-display text-[2.1rem] leading-none tabular-nums mt-2">
                              100%
                            </p>
                          </div>
                          <div>
                            <p className="kicker">Readability</p>
                            <p className="font-display text-[2.1rem] leading-none tabular-nums mt-2">
                              72.1
                            </p>
                          </div>
                        </div>

                        <div className="space-y-2.5">
                          <div className="flex items-center justify-between">
                            <span className="kicker">Keyword Coverage Matrix</span>
                            <span className="font-mono text-[0.68rem] text-[var(--text-muted)]">
                              5/5 matched
                            </span>
                          </div>
                          {KEYWORD_BARS.map((kw) => (
                            <div
                              key={kw.label}
                              className="grid grid-cols-[1fr_76px_26px] gap-3 items-center text-[0.75rem]"
                            >
                              <span className="font-mono truncate text-[var(--text-secondary)]">
                                {kw.label}
                              </span>
                              <div className="h-1.5 bg-[var(--surface-muted)] overflow-hidden">
                                <div
                                  className="h-full"
                                  style={{
                                    width: `${kw.pct}%`,
                                    backgroundColor: "var(--accent)",
                                  }}
                                />
                              </div>
                              <span className="font-mono text-right tabular-nums text-[var(--text-muted)]">
                                {kw.count}×
                              </span>
                            </div>
                          ))}
                        </div>

                        <p className="text-[0.72rem] text-[var(--text-muted)] pt-3 border-t border-[var(--border)] leading-relaxed">
                          Internal content-quality heuristic based on coverage, placement, and
                          readability — never presented as live search engine rankings.
                        </p>
                      </div>
                    )}

                    {activeTab === "strategy" && (
                      <div className="space-y-4 text-[0.84rem]">
                        <div>
                          <p className="kicker mb-1">Campaign Positioning</p>
                          <h3 className="font-display text-[1.35rem] leading-snug">
                            Engineered for early trains and late walks — zero bulk, recycled cotton.
                          </h3>
                        </div>
                        <div className="grid grid-cols-2 gap-3 pt-2">
                          <div className="sheet-flat p-3 space-y-1">
                            <p className="kicker">Primary Segment</p>
                            <p className="font-medium text-[0.82rem]">Urban commuters, 22–35</p>
                            <p className="text-[0.74rem] text-[var(--text-muted)]">
                              Values durable layers over loud logos.
                            </p>
                          </div>
                          <div className="sheet-flat p-3 space-y-1">
                            <p className="kicker">Channel Mix</p>
                            <p className="font-medium text-[0.82rem]">IG · Search · Lifecycle</p>
                            <p className="text-[0.74rem] text-[var(--text-muted)]">
                              30-day launch arc, $5k split.
                            </p>
                          </div>
                        </div>
                        <div className="pt-2 border-t border-[var(--border)] space-y-1.5">
                          <p className="kicker">Messaging Pillars</p>
                          <p className="text-[0.78rem] text-[var(--text-secondary)]">
                            01 &mdash; Half the weight of fleece, built for year-round transit.
                          </p>
                          <p className="text-[0.78rem] text-[var(--text-secondary)]">
                            02 &mdash; Spun from 100% recycled cotton with reinforced seams.
                          </p>
                          <p className="text-[0.78rem] text-[var(--text-secondary)]">
                            03 &mdash; Limited first batch: numbered colors, restocks quarterly.
                          </p>
                        </div>
                      </div>
                    )}

                    {activeTab === "instagram" && (
                      <div className="space-y-4 text-[0.84rem]">
                        <div className="flex items-center justify-between">
                          <p className="kicker">Variation 01 · Carousel Hook</p>
                          <span className="font-mono text-[0.68rem] text-[var(--text-muted)]">
                            Flesch 78.2
                          </span>
                        </div>
                        <blockquote
                          className="border-l-2 pl-4 py-1 space-y-2.5 text-[var(--text)]"
                          style={{ borderColor: "var(--accent)" }}
                        >
                          <p className="leading-relaxed">
                            Your morning train shouldn&apos;t feel like a sauna. Meet the{" "}
                            <strong>AeroFlex recycled cotton hoodie</strong> — featherlight warmth,
                            tailored fit, zero noise.
                          </p>
                          <p className="text-[0.8rem] text-[var(--text-secondary)]">
                            First drop is live in Slate, Clay, and Bone. Tap the link in bio to
                            claim yours before batch 01 closes.
                          </p>
                          <p className="font-mono text-[0.72rem] text-[var(--accent)]">
                            #SustainableBasics #CommuterStreetwear #UrbanWear
                          </p>
                        </blockquote>
                        <div className="pt-3 border-t border-[var(--border)]">
                          <p className="kicker mb-1.5">Variation 02 · Reel Caption</p>
                          <p className="text-[0.8rem] text-[var(--text-secondary)] leading-relaxed">
                            Three weather swings before noon. One lightweight hoodie that actually
                            keeps up. Shop the everyday travel layer today.
                          </p>
                        </div>
                      </div>
                    )}

                    {activeTab === "google" && (
                      <div className="space-y-4">
                        <div className="flex items-center justify-between">
                          <p className="kicker">Responsive Search Ad · Set 01</p>
                          <span className="font-mono text-[0.68rem] text-[var(--text-muted)]">
                            chars verified
                          </span>
                        </div>
                        <div className="space-y-2">
                          <p className="kicker">Headlines (&le; 30 chars)</p>
                          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                            {[
                              { text: "AeroFlex Recycled Hoodie", len: 24 },
                              { text: "Lightweight City Layer", len: 22 },
                              { text: "Commuter Streetwear Drop", len: 24 },
                              { text: "Shop Sustainable Basics", len: 23 },
                            ].map((h) => (
                              <div
                                key={h.text}
                                className="flex items-center justify-between px-3 py-2 border border-[var(--border)] rounded-[3px] bg-[var(--surface-inset)] text-[0.78rem]"
                              >
                                <span className="font-medium truncate">{h.text}</span>
                                <span className="font-mono text-[0.66rem] text-[var(--text-muted)] ml-2">
                                  {h.len}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                        <div className="space-y-2 pt-2 border-t border-[var(--border)]">
                          <p className="kicker">Descriptions (&le; 90 chars)</p>
                          <p className="text-[0.8rem] text-[var(--text-secondary)] px-3 py-2 border border-[var(--border)] rounded-[3px]">
                            Built from 100% recycled cotton for daily commuters. Free shipping on
                            launch orders.
                          </p>
                          <p className="text-[0.8rem] text-[var(--text-secondary)] px-3 py-2 border border-[var(--border)] rounded-[3px]">
                            Breathable, sharp-cut everyday travel layer. Explore limited batch 01
                            colors today.
                          </p>
                        </div>
                      </div>
                    )}

                    <div className="mt-5 pt-3 border-t border-[var(--border)] flex items-center justify-between font-mono text-[0.68rem] text-[var(--text-muted)]">
                      <span>Sample output · click tabs above to inspect</span>
                      <span>7 files · 3 agents</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Workflow Pipeline Section */}
        <section
          id="workflow"
          className="max-w-[1220px] mx-auto px-6 py-20 lg:py-24 border-b border-[var(--border)]"
        >
          <div className="flex flex-wrap items-end justify-between gap-6 mb-12">
            <div className="max-w-xl space-y-2.5">
              <p className="kicker">How the desk runs</p>
              <h2 className="text-[clamp(1.85rem,3vw,2.6rem)] leading-[1.12] tracking-[-0.02em]">
                Three distinct roles, with a hard cap on revision loops.
              </h2>
            </div>
            <div className="inline-flex items-center gap-2 font-mono text-[0.72rem] px-3 py-1.5 border border-[var(--border-strong)] rounded-[3px] text-[var(--text-secondary)] bg-[var(--surface)]">
              <RotateCcw className="w-3.5 h-3.5 text-[var(--accent)]" />
              <span>Copywriter &harr; SEO Reviewer (max 2 revisions)</span>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            {STAGES.map((stage) => (
              <div
                key={stage.num}
                className="sheet p-6 flex flex-col justify-between gap-6"
                style={{
                  borderTopWidth: "2px",
                  borderTopColor: stage.num === "03" ? "var(--accent)" : "var(--border-strong)",
                }}
              >
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[0.8rem] font-medium text-[var(--accent)]">
                      {stage.num}
                    </span>
                    <span className="font-mono text-[0.68rem] uppercase tracking-[0.06em] text-[var(--text-muted)]">
                      {stage.time}
                    </span>
                  </div>
                  <div>
                    <h3 className="text-[1.35rem] leading-tight">{stage.role}</h3>
                    <p className="font-mono text-[0.7rem] text-[var(--text-muted)] mt-1">
                      {stage.file}
                    </p>
                  </div>
                  <p className="text-[0.86rem] text-[var(--text-secondary)] leading-relaxed">
                    {stage.desc}
                  </p>
                </div>

                <ul className="pt-4 border-t border-[var(--border)] space-y-1.5 text-[0.78rem] text-[var(--text-secondary)]">
                  {stage.bullets.map((b) => (
                    <li key={b} className="flex items-center gap-2">
                      <Check className="w-3.5 h-3.5 shrink-0" style={{ color: "var(--ok)" }} />
                      <span>{b}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>

        {/* Deliverables Ledger */}
        <section
          id="deliverables"
          className="max-w-[1220px] mx-auto px-6 py-20 lg:py-24 border-b border-[var(--border)]"
        >
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-start">
            <div className="lg:col-span-4 space-y-4 lg:sticky lg:top-24">
              <p className="kicker">Deliverables</p>
              <h2 className="text-[2rem] leading-[1.14] tracking-[-0.02em]">
                Plain Markdown files you actually own and edit.
              </h2>
              <p className="text-[0.9rem] text-[var(--text-secondary)] leading-relaxed">
                No locked proprietary editor. Every campaign outputs seven clean Markdown files
                ready for live editing, revision notes, ZIP archiving, or PDF export.
              </p>
              <Link
                to={user ? "/campaigns/new" : "/register"}
                className="inline-flex items-center gap-1.5 text-[0.84rem] font-medium text-[var(--accent)] hover:underline underline-offset-4 pt-1"
              >
                Create your first campaign folder
                <ArrowUpRight className="w-4 h-4" />
              </Link>
            </div>

            <div className="lg:col-span-8 sheet overflow-hidden">
              <table className="w-full text-left border-collapse">
                <thead>
                  <tr className="bg-[var(--surface-inset)] border-b border-[var(--border)]">
                    <th className="kicker px-5 py-3">File</th>
                    <th className="kicker px-5 py-3 hidden sm:table-cell">Channel</th>
                    <th className="kicker px-5 py-3">Contents</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--border)] text-[0.84rem]">
                  {DELIVERABLES.map((item) => (
                    <tr
                      key={item.file}
                      className="hover:bg-[var(--surface-muted)]/45 transition-colors"
                    >
                      <td className="px-5 py-3.5 font-mono text-[0.76rem] font-medium whitespace-nowrap">
                        {item.file}
                      </td>
                      <td className="px-5 py-3.5 hidden sm:table-cell">
                        <span className="font-mono text-[0.68rem] uppercase tracking-[0.04em] text-[var(--text-muted)]">
                          {item.channel}
                        </span>
                      </td>
                      <td className="px-5 py-3.5 text-[var(--text-secondary)]">{item.note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </section>

        {/* Studio Capabilities Band */}
        <section id="capabilities" className="max-w-[1220px] mx-auto px-6 py-20 lg:py-24">
          <div className="mb-10 max-w-xl space-y-2">
            <p className="kicker">Inside the Studio</p>
            <h2 className="text-[2rem] leading-[1.15] tracking-[-0.02em]">
              Built like a working agency tool, not a throwaway chat box.
            </h2>
          </div>

          <div className="sheet grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 divide-[var(--border)]">
            {FEATURES.map((f, i) => (
              <div
                key={f.idx}
                className={cn(
                  "p-7 sm:p-8 space-y-2.5",
                  i % 2 === 1 && "md:border-l md:border-[var(--border)]",
                  i >= 2 && "md:border-t md:border-[var(--border)]"
                )}
              >
                <span className="font-mono text-[0.72rem] text-[var(--accent)] font-medium block">
                  {f.idx}
                </span>
                <h3 className="text-[1.25rem] leading-snug">{f.title}</h3>
                <p className="text-[0.86rem] text-[var(--text-secondary)] leading-relaxed max-w-[46ch]">
                  {f.desc}
                </p>
              </div>
            ))}
          </div>
        </section>

        {/* Editorial Closing CTA Band */}
        <section className="border-t border-[var(--border)] bg-[var(--surface-inset)]">
          <div className="max-w-[1220px] mx-auto px-6 py-20 lg:py-24 flex flex-col lg:flex-row lg:items-end justify-between gap-8">
            <div className="space-y-3 max-w-2xl">
              <p className="kicker">Ready when you are</p>
              <h2 className="text-[clamp(2rem,3.6vw,3.1rem)] leading-[1.08] tracking-[-0.022em]">
                Turn your next product brief into a complete launch pack.
              </h2>
              <p className="text-[0.94rem] text-[var(--text-secondary)]">
                Configure OpenAI, Gemini, or local Ollama on the backend — keep API keys off the
                browser, review every edit, and export when ready.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-3 shrink-0">
              <Link
                to={user ? "/campaigns/new" : "/register"}
                className="btn-accent !px-6 !py-3 !text-[0.9rem]"
              >
                {user ? "Launch a campaign" : "Create free account"}
                <ArrowRight className="w-4 h-4" />
              </Link>
              <Link to="/login" className="btn-secondary !px-5 !py-3 !text-[0.9rem]">
                Sign in
              </Link>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[var(--border)] bg-[var(--bg)]">
        <div className="max-w-[1220px] mx-auto px-6 py-8 flex flex-wrap items-center justify-between gap-4 text-[0.78rem] text-[var(--text-muted)]">
          <BrandMark />
          <span>Strategy &middot; Copywriting &middot; SEO Auditing &middot; Markdown Registry</span>
        </div>
      </footer>
    </div>
  );
}
