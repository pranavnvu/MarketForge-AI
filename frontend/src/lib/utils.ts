import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** Parse API timestamps as UTC when no explicit timezone offset is present. */
function parseServerDate(iso: string | null | undefined): Date | null {
  if (!iso) return null;
  const trimmed = iso.trim();
  if (!trimmed) return null;
  const hasOffset = /(?:[zZ]|[+-]\d{2}:?\d{2})$/.test(trimmed);
  const normalized = hasOffset ? trimmed : `${trimmed.replace(" ", "T")}Z`;
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? null : d;
}

export function formatDate(iso: string | null | undefined): string {
  const d = parseServerDate(iso);
  if (!d) return "—";
  return d.toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function formatDateTime(iso: string | null | undefined): string {
  const d = parseServerDate(iso);
  if (!d) return "—";
  return d.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function formatCost(cost: number | null | undefined): string {
  if (cost === null || cost === undefined) return "Not reported";
  return `$${cost.toFixed(cost < 0.01 ? 5 : 4)}`;
}

export function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return value.toLocaleString();
}

export function downloadTextFile(filename: string, content: string): void {
  const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

export function statusBadgeStyle(status: string): { background: string; color: string; borderColor: string } {
  switch (status) {
    case "completed":
    case "approved":
      return { background: "var(--ok-soft)", color: "var(--ok)", borderColor: "var(--ok-border)" };
    case "running":
    case "in_progress":
    case "queued":
      return { background: "var(--info-soft)", color: "var(--info)", borderColor: "var(--info-border)" };
    case "under_review":
    case "needs_revision":
      return { background: "var(--warn-soft)", color: "var(--warn)", borderColor: "var(--warn-border)" };
    case "failed":
      return { background: "var(--err-soft)", color: "var(--err)", borderColor: "var(--err-border)" };
    default:
      return { background: "var(--surface-muted)", color: "var(--text-muted)", borderColor: "var(--border)" };
  }
}

export function statusBadgeClass(_status?: string): string {
  return "status-chip";
}

export function extractErrorMessage(err: unknown, fallback = "Something went wrong."): string {
  if (typeof err === "object" && err !== null) {
    const maybeAxios = err as {
      code?: string;
      response?: { data?: { detail?: unknown } };
      message?: string;
    };
    const detail = maybeAxios.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: string; loc?: Array<string | number> };
      if (first?.msg) {
        const cleaned = first.msg.replace(/^Value error,\s*/i, "");
        const field = first.loc?.[first.loc.length - 1];
        if (typeof field === "string" && field !== "body" && !cleaned.toLowerCase().includes(field.toLowerCase())) {
          return `${field.charAt(0).toUpperCase() + field.slice(1).replace(/_/g, " ")}: ${cleaned}`;
        }
        return cleaned;
      }
    }
    if (maybeAxios.code === "ECONNABORTED") {
      return "Request timed out. Make sure the backend API is running on http://localhost:8000.";
    }
    if (!maybeAxios.response && maybeAxios.message === "Network Error") {
      return "Cannot reach the backend API (http://localhost:8000). Start the backend server and try again.";
    }
    if (maybeAxios.message) return maybeAxios.message;
  }
  return fallback;
}
