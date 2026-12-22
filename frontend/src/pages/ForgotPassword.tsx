import { Check, Loader2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { BrandMark } from "../components/BrandMark";
import { useToast } from "../contexts/ToastContext";
import { authApi } from "../lib/api";
import { extractErrorMessage } from "../lib/utils";

export function ForgotPassword() {
  const toast = useToast();
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [sentMessage, setSentMessage] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await authApi.forgotPassword(email);
      setSentMessage(res.message);
      setDevToken(res.reset_token_preview ?? null);
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to request password reset."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-[var(--bg)] p-6">
      <div className="w-full max-w-[400px] sheet p-8 space-y-6">
        <Link to="/" className="inline-block">
          <BrandMark />
        </Link>
        <div className="space-y-1">
          <h1 className="text-[1.6rem] tracking-[-0.015em]">Reset password</h1>
          <p className="text-[0.84rem] text-[var(--text-muted)]">
            Enter your account email and we will send reset instructions.
          </p>
        </div>

        {sentMessage ? (
          <div className="space-y-4">
            <div
              className="border p-3.5 text-[0.82rem] rounded-[4px] flex gap-2.5"
              style={{
                background: "var(--ok-soft)",
                borderColor: "var(--ok-border)",
                color: "var(--text)",
              }}
            >
              <Check className="w-4 h-4 shrink-0 mt-0.5" style={{ color: "var(--ok)" }} />
              <p>{sentMessage}</p>
            </div>
            {devToken && (
              <div
                className="border p-3.5 text-[0.78rem] rounded-[4px] space-y-2.5"
                style={{ background: "var(--warn-soft)", borderColor: "var(--warn-border)" }}
              >
                <p className="font-semibold" style={{ color: "var(--warn)" }}>
                  Development preview (no mail server configured)
                </p>
                <Link
                  to={`/reset-password?token=${encodeURIComponent(devToken)}`}
                  className="btn-primary w-full"
                >
                  Open reset form
                </Link>
              </div>
            )}
            <Link to="/login" className="btn-secondary w-full">
              Back to sign in
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label htmlFor="fp-email" className="field-label">
                Email address
              </label>
              <input
                id="fp-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="input-base"
              />
            </div>
            <button type="submit" disabled={submitting} className="btn-primary w-full !py-2.5">
              {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
              Send reset link
            </button>
            <Link
              to="/login"
              className="block text-center text-[0.8rem] text-[var(--text-muted)] hover:underline"
            >
              Back to sign in
            </Link>
          </form>
        )}
      </div>
    </div>
  );
}
