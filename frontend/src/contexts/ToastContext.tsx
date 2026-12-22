import { AlertCircle, Check, Info, X } from "lucide-react";
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

type ToastKind = "success" | "error" | "info";

interface ToastItem {
  id: number;
  kind: ToastKind;
  message: string;
}

interface ToastContextValue {
  push: (message: string, kind?: ToastKind) => void;
  success: (message: string) => void;
  error: (message: string) => void;
  info: (message: string) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: number) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const push = useCallback(
    (message: string, kind: ToastKind = "info") => {
      const id = Date.now() + Math.floor(Math.random() * 1000);
      setToasts((prev) => [...prev, { id, kind, message }]);
      window.setTimeout(() => dismiss(id), 4200);
    },
    [dismiss]
  );

  const value = useMemo<ToastContextValue>(
    () => ({
      push,
      success: (m) => push(m, "success"),
      error: (m) => push(m, "error"),
      info: (m) => push(m, "info"),
    }),
    [push]
  );

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div
        role="status"
        aria-live="polite"
        className="fixed bottom-5 right-5 z-50 flex flex-col gap-2 max-w-sm w-full pointer-events-none px-4 sm:px-0"
      >
        {toasts.map((toast) => {
          const accent =
            toast.kind === "success"
              ? "var(--ok)"
              : toast.kind === "error"
                ? "var(--err)"
                : "var(--accent)";
          return (
            <div
              key={toast.id}
              className="pointer-events-auto flex items-start gap-2.5 border bg-[var(--surface)] text-[var(--text)] px-3.5 py-2.5 text-[0.82rem] rounded-[4px]"
              style={{ borderColor: "var(--border-strong)", borderLeftWidth: "3px", borderLeftColor: accent }}
            >
              {toast.kind === "success" && (
                <Check className="w-4 h-4 mt-0.5 shrink-0" style={{ color: accent }} />
              )}
              {toast.kind === "error" && (
                <AlertCircle className="w-4 h-4 mt-0.5 shrink-0" style={{ color: accent }} />
              )}
              {toast.kind === "info" && (
                <Info className="w-4 h-4 mt-0.5 shrink-0" style={{ color: accent }} />
              )}
              <span className="flex-1 leading-snug">{toast.message}</span>
              <button
                type="button"
                onClick={() => dismiss(toast.id)}
                className="text-[var(--text-muted)] hover:text-[var(--text)] transition-colors"
                aria-label="Dismiss notification"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside ToastProvider");
  return ctx;
}
