import { AlertTriangle, ArrowUpRight, Check, Info, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useToast } from "../contexts/ToastContext";
import { analyticsApi, billingApi } from "../lib/api";
import {
  cn,
  extractErrorMessage,
  formatDateTime,
  formatNumber,
  statusBadgeStyle,
} from "../lib/utils";
import type { TokenPack, UsageSummary } from "../types";

function formatUsdCents(cents: number): string {
  return `$${(cents / 100).toFixed(cents % 100 === 0 ? 0 : 2)}`;
}

export function UsageBilling() {
  const toast = useToast();
  const [searchParams, setSearchParams] = useSearchParams();
  const [usage, setUsage] = useState<UsageSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [buyingPackId, setBuyingPackId] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);

  const loadUsage = useCallback(async () => {
    try {
      const data = await analyticsApi.usage();
      setUsage(data);
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to load usage & billing."));
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadUsage();
  }, [loadUsage]);

  // Verify completed Stripe Checkout return
  useEffect(() => {
    const billingState = searchParams.get("billing");
    const sessionId = searchParams.get("session_id");
    if (!billingState) return;

    if (billingState === "canceled") {
      toast.info("Checkout canceled — no charges were made.");
      setSearchParams({}, { replace: true });
      return;
    }

    if (billingState === "success" && sessionId) {
      setVerifying(true);
      billingApi
        .verifySession(sessionId)
        .then((tx) => {
          if (tx.status === "paid") {
            toast.success(
              `Added ${tx.input_tokens.toLocaleString()} input & ${tx.output_tokens.toLocaleString()} output tokens.`
            );
          } else {
            toast.info(`Payment status: ${tx.status}`);
          }
          return loadUsage();
        })
        .catch((err) => {
          toast.error(extractErrorMessage(err, "Could not verify Stripe payment."));
        })
        .finally(() => {
          setVerifying(false);
          setSearchParams({}, { replace: true });
        });
    }
  }, [searchParams, setSearchParams, loadUsage, toast]);

  const handleCheckout = async (pack: TokenPack) => {
    setBuyingPackId(pack.id);
    try {
      const { checkout_url } = await billingApi.createCheckout(pack.id);
      if (checkout_url) {
        window.location.assign(checkout_url);
      }
    } catch (err) {
      toast.error(extractErrorMessage(err, "Could not start Stripe Checkout."));
      setBuyingPackId(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-24 text-[var(--text-muted)] gap-2 text-sm">
        <Loader2 className="w-4 h-4 animate-spin" />
        Loading ledger…
      </div>
    );
  }

  const balance = usage?.balance ?? null;
  const packs = usage?.packs ?? [];
  const completedTransactions = (usage?.transactions ?? []).filter(
    (tx) => tx.status !== "pending"
  );

  const totalInAllowance = balance
    ? balance.free_input_tokens + balance.purchased_input_tokens
    : 0;
  const totalOutAllowance = balance
    ? balance.free_output_tokens + balance.purchased_output_tokens
    : 0;

  const inPctRemaining =
    balance && totalInAllowance > 0
      ? Math.min(100, (balance.total_input_remaining / totalInAllowance) * 100)
      : 0;
  const outPctRemaining =
    balance && totalOutAllowance > 0
      ? Math.min(100, (balance.total_output_remaining / totalOutAllowance) * 100)
      : 0;

  return (
    <div className="space-y-8">
      <div className="pb-5 border-b border-[var(--border)] flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="kicker mb-1.5">Metering &amp; Stripe Billing</p>
          <h1 className="text-[2rem] leading-tight tracking-[-0.02em]">Usage &amp; billing</h1>
        </div>
        {verifying && (
          <span className="inline-flex items-center gap-2 font-mono text-[0.74rem] text-[var(--accent)]">
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
            Verifying Stripe payment…
          </span>
        )}
      </div>

      {/* Exhausted Alert Banner */}
      {balance && !balance.can_generate && (
        <div
          className="border p-4 rounded-[4px] flex items-start gap-3 text-[0.84rem]"
          style={{ background: "var(--err-soft)", borderColor: "var(--err-border)" }}
        >
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--err)" }} />
          <div>
            <p className="font-semibold" style={{ color: "var(--err)" }}>
              Token balance exhausted
            </p>
            <p className="text-[0.8rem] text-[var(--text-secondary)] mt-0.5">
              Your free allowance and purchased tokens are used up. Choose a token pack below to
              resume campaign generation.
            </p>
          </div>
        </div>
      )}

      {balance && balance.can_generate && balance.free_tokens_exhausted && (
        <div
          className="border p-4 rounded-[4px] flex items-start gap-3 text-[0.84rem]"
          style={{ background: "var(--warn-soft)", borderColor: "var(--warn-border)" }}
        >
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--warn)" }} />
          <div>
            <p className="font-semibold" style={{ color: "var(--warn)" }}>
              Free token allowance used up
            </p>
            <p className="text-[0.8rem] text-[var(--text-secondary)] mt-0.5">
              Now drawing from your purchased Stripe reserve ({formatNumber(balance.total_input_remaining)}{" "}
              input / {formatNumber(balance.total_output_remaining)} output remaining).
            </p>
          </div>
        </div>
      )}

      {/* Token Balance Ledger */}
      <section className="sheet grid grid-cols-1 md:grid-cols-2 divide-y md:divide-y-0 md:divide-x divide-[var(--border)]">
        <div className="p-5 space-y-2.5">
          <div className="flex items-center justify-between">
            <p className="kicker">Input Remaining</p>
            <span className="font-mono text-[0.68rem] text-[var(--text-muted)]">
              {inPctRemaining.toFixed(0)}%
            </span>
          </div>
          <p className="font-display text-[2.1rem] leading-none tabular-nums">
            {balance ? formatNumber(balance.total_input_remaining) : "—"}
          </p>
          <div className="h-1.5 bg-[var(--surface-muted)]">
            <div
              className="h-full"
              style={{
                width: `${inPctRemaining}%`,
                backgroundColor:
                  inPctRemaining > 20 ? "var(--primary)" : inPctRemaining > 0 ? "var(--warn)" : "var(--err)",
              }}
            />
          </div>
          {balance && (
            <p className="font-mono text-[0.68rem] text-[var(--text-muted)] tabular-nums">
              {formatNumber(balance.used_input_tokens)} used of {formatNumber(totalInAllowance)}
            </p>
          )}
        </div>

        <div className="p-5 space-y-2.5">
          <div className="flex items-center justify-between">
            <p className="kicker">Output Remaining</p>
            <span className="font-mono text-[0.68rem] text-[var(--text-muted)]">
              {outPctRemaining.toFixed(0)}%
            </span>
          </div>
          <p className="font-display text-[2.1rem] leading-none tabular-nums">
            {balance ? formatNumber(balance.total_output_remaining) : "—"}
          </p>
          <div className="h-1.5 bg-[var(--surface-muted)]">
            <div
              className="h-full"
              style={{
                width: `${outPctRemaining}%`,
                backgroundColor:
                  outPctRemaining > 20 ? "var(--accent)" : outPctRemaining > 0 ? "var(--warn)" : "var(--err)",
              }}
            />
          </div>
          {balance && (
            <p className="font-mono text-[0.68rem] text-[var(--text-muted)] tabular-nums">
              {formatNumber(balance.used_output_tokens)} used of {formatNumber(totalOutAllowance)}
            </p>
          )}
        </div>
      </section>

      {/* Buy More Tokens (Stripe Checkout) */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 className="text-[1.3rem]">Purchase additional tokens</h2>
            <p className="text-[0.82rem] text-[var(--text-muted)] mt-0.5">
              One-time usage top-ups billed securely via Stripe Checkout. Credits never expire.
            </p>
          </div>
          {!usage?.stripe_configured && (
            <span
              className="status-chip"
              style={{ background: "var(--warn-soft)", color: "var(--warn)", borderColor: "var(--warn-border)" }}
            >
              stripe key required
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {packs.map((pack) => (
            <article
              key={pack.id}
              className={cn("sheet p-5 flex flex-col justify-between gap-5")}
              style={{
                borderTopWidth: "2px",
                borderTopColor: pack.recommended ? "var(--accent)" : "var(--border-strong)",
              }}
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <span className="kicker">{pack.name}</span>
                  {pack.recommended && (
                    <span
                      className="status-chip"
                      style={{
                        background: "var(--accent-soft)",
                        color: "var(--accent)",
                        borderColor: "var(--accent-border)",
                      }}
                    >
                      popular
                    </span>
                  )}
                </div>

                <div className="flex items-baseline gap-2">
                  <span className="font-display text-[2.2rem] leading-none tabular-nums">
                    {formatUsdCents(pack.amount_cents)}
                  </span>
                  <span className="font-mono text-[0.7rem] text-[var(--text-muted)]">
                    {pack.unit_rate_label}
                  </span>
                </div>

                <p className="text-[0.8rem] text-[var(--text-secondary)] leading-relaxed">
                  {pack.description}
                </p>

                <ul className="pt-3 border-t border-[var(--border)] space-y-1.5 text-[0.78rem] font-mono tabular-nums text-[var(--text-secondary)]">
                  <li className="flex items-center gap-2">
                    <Check className="w-3.5 h-3.5 shrink-0" style={{ color: "var(--ok)" }} />
                    {pack.input_tokens.toLocaleString()} input tokens
                  </li>
                  <li className="flex items-center gap-2">
                    <Check className="w-3.5 h-3.5 shrink-0" style={{ color: "var(--ok)" }} />
                    {pack.output_tokens.toLocaleString()} output tokens
                  </li>
                </ul>
              </div>

              <button
                type="button"
                onClick={() => handleCheckout(pack)}
                disabled={buyingPackId !== null || !usage?.stripe_configured}
                className={cn(
                  pack.recommended ? "btn-accent" : "btn-primary",
                  "w-full"
                )}
              >
                {buyingPackId === pack.id ? (
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                ) : (
                  <ArrowUpRight className="w-3.5 h-3.5" />
                )}
                {buyingPackId === pack.id ? "Redirecting…" : `Buy ${pack.name}`}
              </button>
            </article>
          ))}
        </div>
      </section>

      {/* Transparency Note */}
      <div
        className="border px-4 py-3 rounded-[4px] flex items-start gap-2.5 text-[0.78rem]"
        style={{ background: "var(--surface-inset)", borderColor: "var(--border-strong)" }}
      >
        <Info className="w-4 h-4 text-[var(--accent)] shrink-0 mt-0.5" />
        <p className="text-[var(--text-secondary)]">
          Tokens are deducted strictly from provider-reported usage on each campaign and revision
          run. Runs where the provider omits token metadata display{" "}
          <strong className="text-[var(--text)]">—</strong> rather than fabricated numbers.
        </p>
      </div>

      {/* Purchase History (hidden when only pending/abandoned checkouts exist) */}
      {completedTransactions.length > 0 && (
        <section className="space-y-3">
          <h2 className="text-[1.2rem]">Purchase history</h2>
          <div className="sheet overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[var(--surface-inset)] border-b border-[var(--border)]">
                  <th className="kicker px-5 py-2.5">Pack</th>
                  <th className="kicker px-5 py-2.5 text-right">Input</th>
                  <th className="kicker px-5 py-2.5 text-right">Output</th>
                  <th className="kicker px-5 py-2.5 text-right">Amount</th>
                  <th className="kicker px-5 py-2.5">Status</th>
                  <th className="kicker px-5 py-2.5 text-right">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--border)] text-[0.8rem]">
                {completedTransactions.map((tx) => (
                  <tr key={tx.id}>
                    <td className="px-5 py-3 font-medium">{tx.pack_name}</td>
                    <td className="px-5 py-3 text-right font-mono text-[0.74rem] tabular-nums">
                      +{tx.input_tokens.toLocaleString()}
                    </td>
                    <td className="px-5 py-3 text-right font-mono text-[0.74rem] tabular-nums">
                      +{tx.output_tokens.toLocaleString()}
                    </td>
                    <td className="px-5 py-3 text-right font-mono text-[0.74rem] tabular-nums">
                      {formatUsdCents(tx.amount_cents)}
                    </td>
                    <td className="px-5 py-3">
                      <span
                        className="status-chip"
                        style={statusBadgeStyle(tx.status === "paid" ? "completed" : "failed")}
                      >
                        {tx.status}
                      </span>
                    </td>
                    <td className="px-5 py-3 text-right text-[0.74rem] text-[var(--text-muted)] tabular-nums">
                      {formatDateTime(tx.completed_at || tx.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
