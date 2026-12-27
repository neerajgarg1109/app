import React, { useEffect, useState } from "react";

import catalogArtwork from "../data/cardArtwork.json";

export const getCardArtwork = card => card.imageUrl || catalogArtwork[card.id];

const SIZE_CLASSES = {
  thumbnail: "max-w-[80px]",
  sm: "max-w-[220px]",
  md: "max-w-[320px]",
  lg: "max-w-[380px]",
};

const ISSUER_THEMES = {
  "HDFC Bank": ["#1e3a5f", "#0d1f36", "HDFC"],
  "Axis Bank": ["#7d2144", "#451024", "AXIS"],
  "SBI Card": ["#16549a", "#0b2e59", "SBI"],
  "ICICI Bank": ["#8a3a1e", "#4e1d0d", "ICICI"],
  "Kotak Mahindra Bank": ["#9a1f2d", "#54101a", "KOTAK"],
  "IDFC FIRST Bank": ["#742336", "#42111d", "IDFC"],
  BOBCARD: ["#a84414", "#66270a", "BOB"],
  "RBL Bank": ["#203b73", "#101f40", "RBL"],
  "YES BANK": ["#184a99", "#0b2859", "YES"],
  "Standard Chartered Bank": ["#0f5a78", "#073042", "SC"],
  "American Express": ["#4b5768", "#27303c", "AMEX"],
  "IndusInd Bank": ["#662144", "#381125", "INDUS"],
  "HSBC India": ["#8f2222", "#4f1010", "HSBC"],
  "Federal Bank": ["#184980", "#0c284a", "FED"],
  "Union Bank of India": ["#1e4682", "#10284c", "UBI"],
  "DBS Bank India": ["#9c2020", "#541010", "DBS"],
  "Canara Bank": ["#0f618a", "#08364f", "CNB"],
  "Bank of India": ["#1d4e89", "#0e2b4e", "BOI"],
  "DCB Bank": ["#1d3b7a", "#0f2147", "DCB"],
  "City Union Bank": ["#264b7d", "#132947", "CUB"],
  "Bandhan Bank": ["#164d73", "#0b2b42", "BND"],
  "Equitas Small Finance Bank": ["#1f536e", "#102d3d", "EQS"],
  "IDBI Bank": ["#126152", "#09362e", "IDBI"],
  "Jammu and Kashmir Bank": ["#165947", "#0b3328", "JKB"],
  "Karur Vysya Bank": ["#1e6145", "#103626", "KVB"],
  "Indian Bank": ["#1b4b8a", "#0e2a50", "IB"],
  "SBM Bank India": ["#28466e", "#15263d", "SBM"],
  "AU Small Finance Bank": ["#5c2d73", "#321640", "AU"],
  "Utkarsh Small Finance Bank": ["#235a70", "#123240", "UTK"],
};

function cardTheme(issuer) {
  if (ISSUER_THEMES[issuer]) return ISSUER_THEMES[issuer];
  const initials = String(issuer || "CARD").split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]).join("").toUpperCase() || "CB";
  return ["#333c4d", "#1a202b", initials];
}

function shortCardTitle(name, issuer) {
  let clean = String(name || "").replace(/\s*Credit Card\s*$/i, "").trim();
  if (issuer && clean.toLowerCase().startsWith(`${issuer.toLowerCase()} `)) {
    const trimmed = clean.slice(issuer.length).trim();
    if (trimmed.length >= 3) clean = trimmed;
  }
  return clean || String(name || "Credit Card");
}

function cleanNetworkLabel(network) {
  const first = String(network || "").replace(/[|,+]/g, "/").split("/")[0].trim().toLowerCase();
  const match = [["rupay", "RuPay"], ["visa", "Visa"], ["mastercard", "Mastercard"], ["american express", "Amex"], ["amex", "Amex"], ["diners", "Diners"], ["jcb", "JCB"]].find(([k]) => first.includes(k));
  return match ? match[1] : "";
}

export default function CreditCardVisual({ card, floating = false, size = "md" }) {
  const imageUrl = getCardArtwork(card);
  const [imageFailed, setImageFailed] = useState(false);

  useEffect(() => setImageFailed(false), [imageUrl]);

  if (imageUrl && !imageFailed) {
    return (
      <div
        className={`relative mx-auto grid w-full place-items-center overflow-hidden rounded-2xl border bg-white ${SIZE_CLASSES[size] || SIZE_CLASSES.md} ${floating ? "ciq-float" : ""}`}
        style={{
          aspectRatio: "1.586 / 1",
          borderColor: "var(--ciq-line)",
          boxShadow: "0 12px 28px -18px rgba(17,19,24,0.22)",
        }}
      >
        <img
          src={imageUrl}
          alt={`${card.name} card`}
          className="absolute inset-0 h-full w-full object-contain"
          loading="lazy"
          decoding="async"
          onError={() => setImageFailed(true)}
        />
      </div>
    );
  }

  const [start, end, monogram] = cardTheme(card.issuer);
  const isThumb = size === "thumbnail";
  const isSmall = size === "sm";
  const shortIssuer = (card.issuer === "Standard Chartered Bank" ? "Standard Chartered" : String(card.issuer || "").replace(/\s*(Small Finance Bank|Bank of India|Mahindra Bank|India)$/i, "").trim()) || monogram;
  const network = cleanNetworkLabel(card.network);

  return (
    <div
      className={`relative mx-auto flex w-full flex-col justify-between overflow-hidden text-white ${isThumb ? "rounded-lg p-1.5" : isSmall ? "rounded-xl p-3.5" : "rounded-2xl p-4 sm:p-5"} ${SIZE_CLASSES[size] || SIZE_CLASSES.md} ${floating ? "ciq-float" : ""}`}
      style={{
        aspectRatio: "1.586 / 1",
        background: `linear-gradient(135deg, ${start} 0%, ${end} 100%)`,
        boxShadow: isThumb
          ? "inset 0 0 0 1px rgba(255,255,255,0.16), 0 4px 10px -4px rgba(17,19,24,0.28)"
          : "inset 0 0 0 1px rgba(255,255,255,0.14), 0 14px 30px -18px rgba(17,19,24,0.45)",
      }}
      role="img"
      aria-label={`${card.name}: illustrative card placeholder`}
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0"
        style={{ background: "radial-gradient(circle at 18% 12%, rgba(255,255,255,0.18), transparent 46%), linear-gradient(115deg, transparent 35%, rgba(255,255,255,0.06) 52%, transparent 68%)" }}
      />
      {isThumb ? (
        <>
          <span aria-hidden="true" className="relative h-2.5 w-3.5 rounded-[3px] border border-white/30 bg-white/15" />
          <span className="relative text-[9px] font-bold tracking-[0.12em] text-white/95 truncate">{monogram}</span>
        </>
      ) : (
        <>
          <div className="relative flex items-start justify-between gap-2">
            <span aria-hidden="true" className={`${isSmall ? "h-5 w-7 rounded-[4px]" : "h-6 w-8 rounded-[5px]"} shrink-0 border border-white/35 bg-gradient-to-br from-white/25 to-white/5`} />
            <span className={`${isSmall ? "text-[9px]" : "text-[10px]"} font-semibold uppercase tracking-[0.12em] text-white/75 text-right truncate max-w-[65%]`}>
              {shortIssuer}
            </span>
          </div>
          <div className="relative flex items-end justify-between gap-2">
            <div className="min-w-0">
              <p className={`${isSmall ? "text-xs leading-tight" : "text-sm sm:text-[15px] leading-snug"} font-semibold tracking-tight text-white line-clamp-2`}>
                {shortCardTitle(card.name, card.issuer)}
              </p>
              <p className="mt-0.5 whitespace-nowrap text-[9px] font-medium uppercase tracking-[0.1em] text-white/55">Illustrative</p>
            </div>
            {network && (
              <span className={`${isSmall ? "text-[9px]" : "text-[10px]"} shrink-0 font-semibold tracking-[0.06em] text-white/80`}>
                {network}
              </span>
            )}
          </div>
        </>
      )}
    </div>
  );
}
