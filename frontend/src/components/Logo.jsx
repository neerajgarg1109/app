import React, { useId } from "react";

export default function Logo({ size = "md", onClick }) {
  const gradId = `fmb-mark-${useId().replace(/:/g, "")}`;
  const dims = size === "lg" ? { box: 40, text: "text-xl sm:text-2xl" } : { box: 32, text: "text-lg sm:text-xl" };
  const Element = onClick ? "button" : "a";
  return (
    <Element
      {...(onClick ? { type: "button", onClick } : { href: `${process.env.PUBLIC_URL || ""}/` })}
      className="inline-flex min-h-11 items-center gap-2 select-none ciq-press"
      aria-label="FindMyBest.cards home"
    >
      <svg
        className="public-brand-mark-svg shrink-0 block"
        viewBox="0 0 64 64"
        width={dims.box}
        height={dims.box}
        aria-hidden="true"
        style={{ filter: "drop-shadow(0 1px 2px rgba(17,19,24,0.10))" }}
      >
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="1" y2="1">
            <stop stopColor="#0a74f0" />
            <stop offset="1" stopColor="#064fa8" />
          </linearGradient>
        </defs>
        <rect width="64" height="64" rx="18" fill={`url(#${gradId})`} />
        <rect x="15" y="16" width="32" height="22" rx="5" fill="#ffffff" fillOpacity="0.34" transform="rotate(-7 31 27)" />
        <rect x="15" y="24" width="34" height="24" rx="5.5" fill="#ffffff" />
        <rect x="21" y="30" width="9" height="6.5" rx="2" fill="#0862d0" />
        <rect x="21" y="40" width="16" height="2.6" rx="1.3" fill="#0862d0" fillOpacity="0.28" />
      </svg>
      <span className={`font-display font-bold tracking-tight ${dims.text}`} style={{ color: "var(--ciq-ink)", whiteSpace: "nowrap" }}>
        <span>FindMyBest</span><span style={{ color: "var(--ciq-teal-600)", fontWeight: 600 }}>.cards</span>
      </span>
    </Element>
  );
}
