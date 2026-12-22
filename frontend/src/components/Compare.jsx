import CreditCardVisual from "./CreditCardVisual";
import React, { useLayoutEffect, useRef, useState } from "react";
import { X, Check } from "lucide-react";

export default function Compare({ cards, onClose, inline = false, showHeading = true }) {
  if (!cards || cards.length === 0) return null;
  const rows = [
    cards.some((c) => typeof c._confidence === "number") && { label: "Match", get: (c) => typeof c._confidence === "number" ? `${c._confidence}%` : "—" },
    cards.some((c) => c._valueEstimate) && { label: "First-year potential", get: (c) => c._valueEstimate ? `Up to ${money(c._valueEstimate.headlinePotential)}` : "Not available" },
    cards.some((c) => c._valueEstimate) && { label: "Estimated net value", get: (c) => c._valueEstimate ? `${money(c._valueEstimate.netLow)}–${money(c._valueEstimate.netHigh)}` : "Not available" },
    { label: "Best for", get: (c) => (c.rewardLine || "") },
    { label: "Annual fee", get: (c) => c.annualFee },
    { label: "Joining fee", get: (c) => c.joiningFee || "See issuer" },
    { label: "Network", get: (c) => c.network },
    { label: "Forex / travel", get: (c) => (c.highlights || []).find((h) => /forex|foreign|international|lounge/i.test(h)) || "No highlighted benefit" },
    { label: "Important limit", get: (c) => (c.highlights || []).find((h) => /cap|limit|exclude|minimum|waiv/i.test(h)) || "See issuer terms" },
  ].filter(Boolean);

  const table = <ComparisonTable cards={cards} rows={rows} />;
  if (inline) return (
    <div className="overflow-hidden rounded-3xl border bg-white">
      {showHeading && <h3 className="border-b px-5 py-4 font-display text-lg font-extrabold">Compare cards</h3>}
      {table}
    </div>
  );
  return (
    <CardDialog label="Compare cards" onClose={onClose}>
      <div className="flex max-h-[90dvh] w-full max-w-5xl flex-col overflow-hidden rounded-t-3xl bg-white sm:rounded-3xl">
        <div className="flex shrink-0 items-center justify-between border-b bg-white px-5 py-2">
          <h2 className="font-display text-lg font-extrabold">Compare cards</h2>
          <button type="button" aria-label="Close comparison" onClick={onClose} className="ciq-press grid h-11 w-11 place-items-center rounded-full border">
            <X className="h-4 w-4" />
          </button>
        </div>
        {table}
      </div>
    </CardDialog>
  );
}

function ComparisonTable({ cards, rows }) {
  const region = useRef(null);
  const [scrollable, setScrollable] = useState(false);
  useLayoutEffect(() => {
    const element = region.current;
    const measure = () => setScrollable(element.scrollWidth > element.clientWidth);
    measure();
    const observer = typeof ResizeObserver === "function" ? new ResizeObserver(measure) : null;
    observer?.observe(element);
    return () => observer?.disconnect();
  }, [cards.length]);
  return (
    <>
      {scrollable && <p className="shrink-0 bg-violet-50 px-4 py-2 text-xs font-semibold text-violet-900">
        Scroll sideways to compare all {cards.length} cards.
      </p>}
      <div ref={region} role="region" aria-label="Card comparison" tabIndex={0}
        className="min-h-0 max-h-[75dvh] overflow-auto focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-violet-600">
        <table className="w-full table-fixed border-separate border-spacing-0 text-left text-sm leading-relaxed [overflow-wrap:anywhere]"
          style={{ minWidth: 112 + cards.length * 182 }}>
          <caption className="sr-only">Fees, rewards and benefits by card</caption>
          <thead>
            <tr>
              <th scope="col" className="sticky left-0 top-0 z-30 w-28 border-b border-r bg-slate-50 p-3">Feature</th>
              {cards.map(card => (
                <th scope="col" key={card.id} className="sticky top-0 z-20 border-b bg-white p-3 align-bottom">
                  <div aria-hidden="true" className="mb-2 w-20 [@media(max-height:480px)]:hidden">
                    <CreditCardVisual card={card} size="sm" />
                  </div>
                  <span className="font-display text-sm font-bold">{card.name}</span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(row => (
              <tr key={row.label} className="even:bg-slate-50/60">
                <th scope="row" className="sticky left-0 z-10 border-b border-r bg-slate-50 p-3 text-[13px] font-semibold">{row.label}</th>
                {cards.map(card => <td key={card.id} className="border-b p-3 align-top">{row.get(card) || "See issuer terms"}</td>)}
              </tr>
            ))}
            <tr>
              <th scope="row" className="sticky left-0 z-10 border-r bg-slate-50 p-3 align-top text-[13px] font-semibold">Top perks</th>
              {cards.map(card => (
                <td key={card.id} className="p-3 align-top">
                  <ul className="space-y-2">
                    {(card.highlights || []).slice(0, 3).map(highlight => (
                      <li key={highlight} className="flex items-start gap-1">
                        <Check className="mt-1 h-3 w-3 shrink-0" style={{ color: "var(--ciq-teal-600)" }} /> {highlight}
                      </li>
                    ))}
                  </ul>
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
    </>
  );
}

// Native modal dialogs keep keyboard focus inside the active card or form.
export function CardDialog({ label, onClose, children }) {
  const ref = useRef(null);
  useLayoutEffect(() => {
    const dialog = ref.current;
    const previous = document.activeElement;
    const overflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    if (dialog.showModal) dialog.showModal();
    else {
      dialog.setAttribute("open", "");
      dialog.querySelector("button:not(:disabled)")?.focus();
    }
    return () => {
      document.body.style.overflow = overflow;
      dialog.close?.();
      previous?.focus({ preventScroll: true });
    };
  }, []);

  return (
    <dialog ref={ref} aria-label={label} aria-modal="true"
      onCancel={event => { event.preventDefault(); onClose(); }}
      onClick={event => { if (event.target === event.currentTarget) onClose(); }}
      className="fixed inset-0 m-0 flex h-full max-h-none w-full max-w-none items-end justify-center border-0 bg-black/40 p-0 text-inherit backdrop:bg-transparent sm:items-center sm:p-5">
      {children}
    </dialog>
  );
}

function money(value) { return new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 }).format(value); }
