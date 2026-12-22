import { ArrowRight, Loader2 } from "lucide-react";
import { useState } from "react";
import { cn } from "../lib/utils";
import type { CampaignBrief } from "../types";

const PLATFORM_OPTIONS = [
  "Instagram",
  "Facebook",
  "Google Ads",
  "Email",
  "LinkedIn",
  "TikTok",
  "X / Twitter",
  "YouTube",
];

interface CampaignFormProps {
  submitting: boolean;
  onSubmit: (payload: CampaignBrief & { campaign_name?: string; auto_generate: boolean }) => void;
}

export function CampaignForm({ submitting, onSubmit }: CampaignFormProps) {
  const [campaignName, setCampaignName] = useState("");
  const [brandName, setBrandName] = useState("");
  const [productName, setProductName] = useState("");
  const [productDescription, setProductDescription] = useState("");
  const [targetAudience, setTargetAudience] = useState("");
  const [targetLocation, setTargetLocation] = useState("Global");
  const [marketingObjectives, setMarketingObjectives] = useState("");
  const [campaignBudget, setCampaignBudget] = useState("");
  const [preferredPlatforms, setPreferredPlatforms] = useState<string[]>([
    "Instagram",
    "Facebook",
    "Google Ads",
    "Email",
  ]);
  const [brandTone, setBrandTone] = useState("Direct, clear, and grounded");
  const [campaignDuration, setCampaignDuration] = useState("30 days");
  const [additionalInstructions, setAdditionalInstructions] = useState("");
  const [autoGenerate, setAutoGenerate] = useState(true);

  const togglePlatform = (platform: string) => {
    setPreferredPlatforms((prev) =>
      prev.includes(platform) ? prev.filter((p) => p !== platform) : [...prev, platform]
    );
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({
      campaign_name: campaignName.trim() || undefined,
      brand_name: brandName.trim(),
      product_name: productName.trim(),
      product_description: productDescription.trim(),
      target_audience: targetAudience.trim(),
      target_location: targetLocation.trim() || "Global",
      marketing_objectives: marketingObjectives.trim(),
      campaign_budget: campaignBudget.trim() || "Not specified",
      preferred_platforms:
        preferredPlatforms.length > 0 ? preferredPlatforms : ["Instagram", "Google Ads"],
      brand_tone: brandTone.trim() || "Clear and engaging",
      campaign_duration: campaignDuration.trim() || "30 days",
      additional_instructions: additionalInstructions.trim(),
      auto_generate: autoGenerate,
    });
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      <fieldset className="sheet p-6 space-y-4">
        <legend className="kicker sr-only">Brand and Product</legend>
        <div className="flex items-baseline gap-2.5 pb-2 border-b border-[var(--border)]">
          <span className="font-mono text-[0.72rem] text-[var(--accent)]">01</span>
          <h2 className="text-[1.15rem]">Brand &amp; product</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="cf-brand" className="field-label">
              Brand name *
            </label>
            <input
              id="cf-brand"
              required
              value={brandName}
              onChange={(e) => setBrandName(e.target.value)}
              placeholder="e.g. UrbanWear"
              className="input-base"
            />
          </div>
          <div>
            <label htmlFor="cf-product" className="field-label">
              Product or service *
            </label>
            <input
              id="cf-product"
              required
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              placeholder="e.g. AeroFlex Recycled Hoodie"
              className="input-base"
            />
          </div>
        </div>

        <div>
          <label htmlFor="cf-name" className="field-label">
            Campaign title <span className="font-normal text-[var(--text-muted)]">(optional)</span>
          </label>
          <input
            id="cf-name"
            value={campaignName}
            onChange={(e) => setCampaignName(e.target.value)}
            placeholder="Leave blank to let Strategy name it"
            className="input-base"
          />
        </div>

        <div>
          <label htmlFor="cf-desc" className="field-label">
            Product description *
          </label>
          <textarea
            id="cf-desc"
            required
            minLength={10}
            rows={4}
            value={productDescription}
            onChange={(e) => setProductDescription(e.target.value)}
            placeholder="Key specs, differentiators, pricing, proof points…"
            className="input-base resize-y"
          />
        </div>
      </fieldset>

      <fieldset className="sheet p-6 space-y-4">
        <legend className="kicker sr-only">Audience and Objectives</legend>
        <div className="flex items-baseline gap-2.5 pb-2 border-b border-[var(--border)]">
          <span className="font-mono text-[0.72rem] text-[var(--accent)]">02</span>
          <h2 className="text-[1.15rem]">Audience &amp; objectives</h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label htmlFor="cf-audience" className="field-label">
              Target audience *
            </label>
            <input
              id="cf-audience"
              required
              value={targetAudience}
              onChange={(e) => setTargetAudience(e.target.value)}
              placeholder="e.g. Daily commuters aged 22–35"
              className="input-base"
            />
          </div>
          <div>
            <label htmlFor="cf-location" className="field-label">
              Target location
            </label>
            <input
              id="cf-location"
              value={targetLocation}
              onChange={(e) => setTargetLocation(e.target.value)}
              placeholder="e.g. United States & UK"
              className="input-base"
            />
          </div>
        </div>

        <div>
          <label htmlFor="cf-objectives" className="field-label">
            Marketing objectives *
          </label>
          <input
            id="cf-objectives"
            required
            value={marketingObjectives}
            onChange={(e) => setMarketingObjectives(e.target.value)}
            placeholder="e.g. 500 launch orders in 30 days, grow email list"
            className="input-base"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label htmlFor="cf-budget" className="field-label">
              Budget
            </label>
            <input
              id="cf-budget"
              value={campaignBudget}
              onChange={(e) => setCampaignBudget(e.target.value)}
              placeholder="e.g. $5,000"
              className="input-base"
            />
          </div>
          <div>
            <label htmlFor="cf-duration" className="field-label">
              Duration
            </label>
            <input
              id="cf-duration"
              value={campaignDuration}
              onChange={(e) => setCampaignDuration(e.target.value)}
              placeholder="e.g. 30 days"
              className="input-base"
            />
          </div>
          <div>
            <label htmlFor="cf-tone" className="field-label">
              Brand voice
            </label>
            <input
              id="cf-tone"
              value={brandTone}
              onChange={(e) => setBrandTone(e.target.value)}
              placeholder="e.g. Understated, sharp, warm"
              className="input-base"
            />
          </div>
        </div>
      </fieldset>

      <fieldset className="sheet p-6 space-y-4">
        <legend className="kicker sr-only">Channels and Instructions</legend>
        <div className="flex items-baseline gap-2.5 pb-2 border-b border-[var(--border)]">
          <span className="font-mono text-[0.72rem] text-[var(--accent)]">03</span>
          <h2 className="text-[1.15rem]">Channels &amp; notes</h2>
        </div>

        <div>
          <span className="field-label">Preferred platforms</span>
          <div className="flex flex-wrap gap-1.5">
            {PLATFORM_OPTIONS.map((platform) => {
              const selected = preferredPlatforms.includes(platform);
              return (
                <button
                  key={platform}
                  type="button"
                  onClick={() => togglePlatform(platform)}
                  aria-pressed={selected}
                  className={cn(
                    "px-2.5 py-1 rounded-[3px] text-[0.78rem] font-medium border transition-colors cursor-pointer",
                    selected
                      ? "bg-[var(--primary)] text-[var(--primary-ink)] border-[var(--primary)]"
                      : "bg-[var(--surface)] text-[var(--text-secondary)] border-[var(--border-strong)] hover:bg-[var(--surface-muted)]"
                  )}
                >
                  {platform}
                </button>
              );
            })}
          </div>
        </div>

        <div>
          <label htmlFor="cf-notes" className="field-label">
            Additional instructions
          </label>
          <textarea
            id="cf-notes"
            rows={3}
            value={additionalInstructions}
            onChange={(e) => setAdditionalInstructions(e.target.value)}
            placeholder="Offers, compliance rules, banned phrases, competitor context…"
            className="input-base resize-y"
          />
        </div>

        <label className="flex items-center gap-2.5 text-[0.84rem] cursor-pointer select-none pt-1">
          <input
            type="checkbox"
            checked={autoGenerate}
            onChange={(e) => setAutoGenerate(e.target.checked)}
            className="w-4 h-4"
          />
          <span>Run the three-agent workflow immediately after saving</span>
        </label>
      </fieldset>

      <div className="flex items-center justify-end gap-3 pt-1">
        <button type="submit" disabled={submitting} className="btn-accent !px-5 !py-2.5">
          {submitting ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              Saving…
            </>
          ) : (
            <>
              {autoGenerate ? "Save brief & run desk" : "Save draft brief"}
              <ArrowRight className="w-4 h-4" />
            </>
          )}
        </button>
      </div>
    </form>
  );
}
