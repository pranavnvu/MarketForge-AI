import { ArrowLeft } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { CampaignForm } from "../components/CampaignForm";
import { useToast } from "../contexts/ToastContext";
import { campaignsApi } from "../lib/api";
import { extractErrorMessage } from "../lib/utils";
import type { CampaignBrief } from "../types";

export function NewCampaign() {
  const navigate = useNavigate();
  const toast = useToast();
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (
    payload: CampaignBrief & { campaign_name?: string; auto_generate: boolean }
  ) => {
    setSubmitting(true);
    try {
      const created = await campaignsApi.create(payload);
      toast.success(
        payload.auto_generate ? "Brief saved and workflow started." : "Draft brief saved."
      );
      navigate(`/workspace/${created.id}`);
    } catch (err) {
      toast.error(extractErrorMessage(err, "Failed to create campaign."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div className="pb-5 border-b border-[var(--border)]">
        <Link
          to="/campaigns"
          className="inline-flex items-center gap-1.5 text-[0.78rem] text-[var(--text-muted)] hover:text-[var(--text)] mb-3"
        >
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to campaigns
        </Link>
        <p className="kicker mb-1">New Brief</p>
        <h1 className="text-[2rem] leading-tight tracking-[-0.02em]">Campaign intake</h1>
        <p className="text-[0.875rem] text-[var(--text-secondary)] mt-1.5 max-w-[60ch]">
          Fill in the brief below. Strategy, Copywriting, and SEO Review will execute sequentially
          and save editable Markdown files into the campaign studio.
        </p>
      </div>

      <CampaignForm submitting={submitting} onSubmit={handleSubmit} />
    </div>
  );
}
