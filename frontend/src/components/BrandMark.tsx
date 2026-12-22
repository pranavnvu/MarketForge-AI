import { cn } from "../lib/utils";

interface BrandMarkProps {
  className?: string;
  showText?: boolean;
  subtitle?: string;
  size?: "sm" | "md";
}

export function BrandMark({
  className,
  showText = true,
  subtitle,
  size = "sm",
}: BrandMarkProps) {
  const iconSize = size === "md" ? 30 : 26;

  return (
    <span className={cn("inline-flex items-center gap-2.5 select-none", className)}>
      <span
        className="inline-flex items-center justify-center rounded-[5px] shrink-0"
        style={{
          boxShadow: "0 2px 8px -3px rgba(0,0,0,0.45)",
          outline: "1px solid color-mix(in oklab, var(--border-strong) 70%, transparent)",
          outlineOffset: "-1px",
        }}
      >
        <svg
          width={iconSize}
          height={iconSize}
          viewBox="0 0 32 32"
          fill="none"
          aria-hidden="true"
          className="shrink-0 block"
        >
          <rect width="32" height="32" rx="5" fill="var(--primary)" />
          <path
            d="M8 23V9h3.2l4.8 8.2L20.8 9H24v14h-2.8v-8.8L16.7 22h-1.4l-4.5-7.8V23H8z"
            fill="var(--primary-ink)"
          />
          <rect x="21" y="21" width="5" height="5" rx="0.75" fill="var(--accent)" />
        </svg>
      </span>
      {showText && (
        <span className="flex flex-col leading-none">
          <span
            className={cn(
              "font-display font-semibold tracking-[-0.02em] text-[var(--text)]",
              size === "md" ? "text-[1.2rem]" : "text-[1.12rem]"
            )}
          >
            MarketForge
          </span>
          {subtitle && (
            <span className="font-mono text-[0.6rem] uppercase tracking-[0.14em] text-[var(--text-muted)] mt-1">
              {subtitle}
            </span>
          )}
        </span>
      )}
    </span>
  );
}
