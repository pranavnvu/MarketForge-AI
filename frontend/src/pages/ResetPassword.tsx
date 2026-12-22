import { Loader2 } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { BrandMark } from "../components/BrandMark";
import { useToast } from "../contexts/ToastContext";
import { authApi } from "../lib/api";
import { extractErrorMessage } from "../lib/utils";

export function ResetPassword() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const toast = useToast();
  const [token, setToken] = useState(params.get("token") || "");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await authApi.resetPassword(token, password);
      toast.success(res.message);
      navigate("/login");
    } catch (err) {
      toast.error(extractErrorMessage(err, "Password reset failed."));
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
          <h1 className="text-[1.6rem] tracking-[-0.015em]">Choose a new password</h1>
          <p className="text-[0.84rem] text-[var(--text-muted)]">
            Paste your reset token and set a strong password.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="rp-token" className="field-label">
              Reset token
            </label>
            <input
              id="rp-token"
              type="text"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="Paste token"
              className="input-base font-mono text-[0.78rem]"
            />
          </div>
          <div>
            <label htmlFor="rp-pass" className="field-label">
              New password
            </label>
            <input
              id="rp-pass"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              className="input-base"
            />
          </div>
          <button type="submit" disabled={submitting} className="btn-primary w-full !py-2.5">
            {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
            Update password
          </button>
        </form>
      </div>
    </div>
  );
}
