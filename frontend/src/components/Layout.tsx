import {
  BarChart2,
  ChevronRight,
  LayoutGrid,
  LogOut,
  Megaphone,
  Menu,
  Moon,
  PenTool,
  Plus,
  ReceiptText,
  SlidersHorizontal,
  Sun,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { useTheme } from "../contexts/ThemeContext";
import { billingApi, campaignsApi } from "../lib/api";
import { cn, formatNumber } from "../lib/utils";
import type { TokenBalance } from "../types";
import { BrandMark } from "./BrandMark";

const WORKSPACE_NAV = [
  { to: "/dashboard", label: "Overview", icon: LayoutGrid },
  { to: "/campaigns", label: "Campaigns", icon: Megaphone },
  { to: "/workspace", label: "Studio Desk", icon: PenTool },
  { to: "/seo", label: "SEO Audits", icon: BarChart2 },
];

const ACCOUNT_NAV = [
  { to: "/usage", label: "Usage & Billing", icon: ReceiptText },
  { to: "/settings", label: "Settings", icon: SlidersHorizontal },
];

function getInitials(name: string | undefined): string {
  if (!name) return "MF";
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  }
  return parts[0].slice(0, 2).toUpperCase();
}

export function Layout() {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [campaignCount, setCampaignCount] = useState<number | null>(null);
  const [hasRunningCampaign, setHasRunningCampaign] = useState(false);
  const [balance, setBalance] = useState<TokenBalance | null>(null);

  useEffect(() => {
    let active = true;
    campaignsApi
      .list()
      .then((list) => {
        if (!active) return;
        setCampaignCount(list.length);
        setHasRunningCampaign(
          list.some((c) => ["queued", "running", "needs_revision"].includes(c.campaign_status))
        );
      })
      .catch(() => {});

    billingApi
      .balance()
      .then((bal) => {
        if (active) setBalance(bal);
      })
      .catch(() => {});

    return () => {
      active = false;
    };
  }, [location.pathname]);

  const handleLogout = async () => {
    await logout();
    navigate("/login");
  };

  const renderNavLink = (
    item: (typeof WORKSPACE_NAV)[number],
    meta?: { badge?: string | number | null; liveDot?: boolean }
  ) => {
    const { to, label, icon: Icon } = item;
    return (
      <NavLink
        key={to}
        to={to}
        onClick={() => setSidebarOpen(false)}
        className={({ isActive }) =>
          cn(
            "group relative flex items-center gap-2.5 px-2.5 py-2 text-[0.84rem] rounded-[5px] transition-all duration-150",
            isActive ? "nav-item-active" : "nav-item-idle"
          )
        }
      >
        {({ isActive }) => (
          <>
            {isActive && (
              <span
                aria-hidden="true"
                className="absolute -left-[1px] top-1.5 bottom-1.5 w-[2.5px] rounded-r-[2px]"
                style={{ backgroundColor: "var(--accent)" }}
              />
            )}
            <span
              className={cn(
                "inline-flex items-center justify-center w-6 h-6 rounded-[4px] shrink-0 transition-colors",
                isActive
                  ? "bg-[var(--accent-soft)] text-[var(--accent)]"
                  : "text-[var(--text-muted)] group-hover:text-[var(--text)]"
              )}
            >
              <Icon className="w-[15px] h-[15px]" strokeWidth={isActive ? 2 : 1.75} />
            </span>
            <span className="flex-1 truncate">{label}</span>
            {meta?.liveDot && (
              <span
                className="w-1.5 h-1.5 rounded-full shrink-0 animate-pulse"
                style={{ backgroundColor: "var(--ok)" }}
                title="Campaign workflow running"
              />
            )}
            {meta?.badge !== undefined && meta.badge !== null && !meta.liveDot && (
              <span className="font-mono text-[0.68rem] tabular-nums px-1.5 py-0.5 rounded-[3px] bg-[var(--surface-inset)] border border-[var(--border)] text-[var(--text-muted)]">
                {meta.badge}
              </span>
            )}
            {isActive && !meta?.liveDot && (
              <ChevronRight className="w-3.5 h-3.5 text-[var(--text-muted)] shrink-0 opacity-70" />
            )}
          </>
        )}
      </NavLink>
    );
  };

  const totalTokens = balance
    ? balance.free_input_tokens +
      balance.purchased_input_tokens +
      balance.free_output_tokens +
      balance.purchased_output_tokens
    : 0;
  const remainingTokens = balance
    ? balance.total_input_remaining + balance.total_output_remaining
    : 0;
  const tokenPct = totalTokens > 0 ? Math.min(100, (remainingTokens / totalTokens) * 100) : 0;

  return (
    <div className="min-h-screen flex bg-[var(--bg)] text-[var(--text)]">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/45 backdrop-blur-[1px] lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Left Rail */}
      <aside
        className={cn(
          "sidebar-rail fixed lg:sticky top-0 left-0 z-40 h-screen w-[256px] shrink-0 flex flex-col transition-transform duration-150",
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        {/* Brand Masthead */}
        <div className="pt-8 pb-5 px-4 flex items-center justify-between border-b border-[var(--border)]">
          <Link to="/dashboard" onClick={() => setSidebarOpen(false)} className="min-w-0">
            <BrandMark size="md" subtitle="Campaign Desk" />
          </Link>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1 text-[var(--text-muted)] hover:text-[var(--text)]"
            aria-label="Close navigation"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Primary Action */}
        <div className="px-3.5 pt-4 pb-2">
          <Link
            to="/campaigns/new"
            onClick={() => setSidebarOpen(false)}
            className="sidebar-cta"
          >
            <span>New Brief</span>
            <span className="sidebar-cta-icon" aria-hidden="true">
              <Plus className="w-3.5 h-3.5" strokeWidth={2.5} />
            </span>
          </Link>
        </div>

        {/* Navigation Groups */}
        <nav className="flex-1 px-3 py-4 overflow-y-auto space-y-6">
          <div>
            <div className="flex items-center gap-2.5 px-2.5 mb-2">
              <p className="kicker shrink-0">Desk</p>
              <span className="h-px flex-1 bg-[var(--border)]" aria-hidden="true" />
            </div>
            <div className="space-y-1">
              {WORKSPACE_NAV.map((item) =>
                renderNavLink(item, {
                  badge:
                    item.to === "/campaigns" && campaignCount !== null && campaignCount > 0
                      ? campaignCount
                      : undefined,
                  liveDot: item.to === "/workspace" && hasRunningCampaign,
                })
              )}
            </div>
          </div>

          <div>
            <div className="flex items-center gap-2.5 px-2.5 mb-2">
              <p className="kicker shrink-0">Account</p>
              <span className="h-px flex-1 bg-[var(--border)]" aria-hidden="true" />
            </div>
            <div className="space-y-1">{ACCOUNT_NAV.map((item) => renderNavLink(item))}</div>
          </div>
        </nav>

        {/* Bottom Dock: Token Meter + Profile + Controls */}
        <div className="p-3 border-t border-[var(--border)] space-y-2.5 bg-[var(--surface-inset)]/55">
          {balance && (
            <Link
              to="/usage"
              onClick={() => setSidebarOpen(false)}
              className="block rounded-[5px] border border-[var(--border)] bg-[var(--surface)] px-3 py-2.5 hover:border-[var(--border-strong)] transition-colors"
            >
              <div className="flex items-center justify-between text-[0.68rem] mb-1.5">
                <span className="font-mono uppercase tracking-[0.07em] text-[var(--text-muted)]">
                  Token Reserve
                </span>
                <span className="font-mono tabular-nums font-medium text-[var(--text)]">
                  {tokenPct.toFixed(0)}%
                </span>
              </div>
              <div className="h-1 bg-[var(--surface-muted)] rounded-full overflow-hidden">
                <div
                  className="h-full rounded-full transition-all duration-300"
                  style={{
                    width: `${tokenPct}%`,
                    backgroundColor:
                      tokenPct > 20 ? "var(--accent)" : tokenPct > 0 ? "var(--warn)" : "var(--err)",
                  }}
                />
              </div>
              <p className="font-mono text-[0.65rem] text-[var(--text-muted)] tabular-nums mt-1.5">
                {formatNumber(balance.total_input_remaining)} in ·{" "}
                {formatNumber(balance.total_output_remaining)} out
              </p>
            </Link>
          )}

          <div className="flex items-center gap-2.5 px-1.5 pt-0.5">
            <div className="w-8 h-8 rounded-[5px] bg-[var(--accent-soft)] border border-[var(--accent-border)] text-[var(--accent)] flex items-center justify-center font-mono font-semibold text-[0.72rem] uppercase shrink-0">
              {getInitials(user?.name)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-[0.8rem] font-semibold truncate leading-tight text-[var(--text)]">
                {user?.name}
              </p>
              <p className="text-[0.69rem] text-[var(--text-muted)] truncate mt-0.5">
                {user?.email}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-1.5">
            <button
              type="button"
              onClick={toggleTheme}
              className="btn-secondary !py-1.5 !text-[0.74rem]"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
              {theme === "dark" ? "Paper" : "Charcoal"}
            </button>
            <button
              type="button"
              onClick={handleLogout}
              className="btn-secondary !py-1.5 !text-[0.74rem]"
            >
              <LogOut className="w-3.5 h-3.5" />
              Sign out
            </button>
          </div>
        </div>
      </aside>

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="lg:hidden h-14 flex items-center justify-between px-4 border-b border-[var(--border)] bg-[var(--surface)] sticky top-0 z-20">
          <button
            type="button"
            onClick={() => setSidebarOpen(true)}
            className="p-1.5 text-[var(--text)]"
            aria-label="Open navigation"
          >
            <Menu className="w-5 h-5" />
          </button>
          <BrandMark />
          <button
            type="button"
            onClick={toggleTheme}
            className="p-1.5 text-[var(--text-muted)]"
            aria-label="Toggle theme"
          >
            {theme === "dark" ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
          </button>
        </header>

        <main className="flex-1 p-5 sm:p-8 lg:px-10 lg:py-9 max-w-[1360px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
