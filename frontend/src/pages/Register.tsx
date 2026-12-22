import { Eye, EyeOff, Loader2 } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { BrandMark } from "../components/BrandMark";
import { useAuth } from "../contexts/AuthContext";
import { useToast } from "../contexts/ToastContext";
import { extractErrorMessage } from "../lib/utils";

export function Register() {
  const { register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setErrorMsg(null);
    try {
      await register(name, email, password);
      toast.success("Account created.");
      navigate("/dashboard");
    } catch (err) {
      const msg = extractErrorMessage(err, "Could not create account.");
      setErrorMsg(msg);
      toast.error(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-[var(--bg)] text-[var(--text)]">
      <div className="hidden lg:flex lg:col-span-5 flex-col justify-between p-12 border-r border-[var(--border)] bg-[var(--surface-inset)]">
        <Link to="/">
          <BrandMark subtitle="Campaign Desk" />
        </Link>
        <div className="space-y-4 max-w-sm">
          <p className="kicker">New Workspace</p>
          <h2 className="text-[1.9rem] leading-[1.18] tracking-[-0.015em]">
            Set up your own campaign desk in under a minute.
          </h2>
          <p className="text-[0.88rem] text-[var(--text-secondary)] leading-relaxed">
            Draft briefs, run background strategy and copy reviews, edit Markdown deliverables, and
            export PDF or ZIP packages.
          </p>
        </div>
        <p className="font-mono text-[0.7rem] text-[var(--text-muted)]">
          MarketForge &middot; Editorial Marketing Desk
        </p>
      </div>

      <div className="lg:col-span-7 flex flex-col justify-center items-center p-6 sm:p-12">
        <div className="w-full max-w-[380px] space-y-7">
          <div className="lg:hidden">
            <Link to="/">
              <BrandMark />
            </Link>
          </div>
          <div className="space-y-1.5">
            <h1 className="text-[1.9rem] leading-tight tracking-[-0.02em]">Create account</h1>
            <p className="text-[0.875rem] text-[var(--text-muted)]">
              Start your MarketForge workspace.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {errorMsg && (
              <div
                role="alert"
                className="border px-3.5 py-2.5 rounded-[4px] text-[0.8rem] leading-snug"
                style={{
                  background: "var(--err-soft)",
                  borderColor: "var(--err-border)",
                  color: "var(--err)",
                }}
              >
                {errorMsg}
              </div>
            )}
            <div>
              <label htmlFor="reg-name" className="field-label">
                Full Name
              </label>
              <input
                id="reg-name"
                type="text"
                required
                minLength={2}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Alex Rivera"
                className="input-base"
              />
            </div>
            <div>
              <label htmlFor="reg-email" className="field-label">
                Email
              </label>
              <input
                id="reg-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="input-base"
              />
            </div>
            <div>
              <label htmlFor="reg-password" className="field-label">
                Password
              </label>
              <div className="relative">
                <input
                  id="reg-password"
                  type={showPassword ? "text" : "password"}
                  required
                  minLength={8}
                  autoComplete="new-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 8 characters"
                  className="input-base !pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 text-[var(--text-muted)] hover:text-[var(--text)] p-1 cursor-pointer"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>
            <button type="submit" disabled={submitting} className="btn-primary w-full !py-2.5 mt-2">
              {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
              Create account
            </button>
          </form>

          <p className="text-[0.82rem] text-[var(--text-muted)] pt-4 border-t border-[var(--border)]">
            Already registered?{" "}
            <Link to="/login" className="text-[var(--text)] font-medium underline underline-offset-4">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
