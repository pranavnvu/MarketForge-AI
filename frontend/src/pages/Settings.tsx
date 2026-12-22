import { Loader2, Moon, Sun } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../contexts/AuthContext";
import { useTheme } from "../contexts/ThemeContext";
import { useToast } from "../contexts/ToastContext";
import { authApi } from "../lib/api";
import { extractErrorMessage } from "../lib/utils";

export function Settings() {
  const { user, refreshUser } = useAuth();
  const { theme, setTheme } = useTheme();
  const toast = useToast();

  const [name, setName] = useState(user?.name || "");
  const [savingProfile, setSavingProfile] = useState(false);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavingProfile(true);
    try {
      await authApi.updateProfile(name.trim());
      await refreshUser();
      toast.success("Profile updated.");
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to update profile."));
    } finally {
      setSavingProfile(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-6">
      <div className="pb-5 border-b border-[var(--border)]">
        <p className="kicker mb-1.5">Preferences</p>
        <h1 className="text-[2rem] leading-tight tracking-[-0.02em]">Settings</h1>
      </div>

      {/* Profile */}
      <form onSubmit={handleSaveProfile} className="sheet p-6 space-y-4">
        <h2 className="text-[1.1rem]">Profile</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label htmlFor="st-name" className="field-label">
              Full name
            </label>
            <input
              id="st-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              minLength={2}
              className="input-base"
            />
          </div>
          <div>
            <label htmlFor="st-email" className="field-label">
              Email
            </label>
            <input
              id="st-email"
              value={user?.email || ""}
              disabled
              className="input-base opacity-60 cursor-not-allowed"
            />
          </div>
        </div>
        <button type="submit" disabled={savingProfile} className="btn-primary !text-[0.8rem]">
          {savingProfile && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
          Save changes
        </button>
      </form>

      {/* Theme */}
      <div className="sheet p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-[1.1rem]">Appearance</h2>
          <p className="text-[0.8rem] text-[var(--text-muted)] mt-0.5">
            Switch between warm paper (light) and charcoal (dark).
          </p>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setTheme("light")}
            className={theme === "light" ? "btn-primary !text-[0.8rem]" : "btn-secondary !text-[0.8rem]"}
          >
            <Sun className="w-3.5 h-3.5" /> Paper
          </button>
          <button
            type="button"
            onClick={() => setTheme("dark")}
            className={theme === "dark" ? "btn-primary !text-[0.8rem]" : "btn-secondary !text-[0.8rem]"}
          >
            <Moon className="w-3.5 h-3.5" /> Charcoal
          </button>
        </div>
      </div>
    </div>
  );
}
