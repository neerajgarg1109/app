import CreditCardVisual from "./CreditCardVisual";
import React, { useEffect, useRef, useState } from "react";
import { GitCompare, Plus, Search, Share2, X } from "lucide-react";
import Compare from "./Compare";
import { getCard } from "../api";

export function matchesSearch(value, query) {
  const text = value.toLowerCase();
  return query.toLowerCase().trim().split(/\s+/).every(word => text.includes(word));
}

export function CardShare({ selected, compact = false }) {
  const [feedback, setFeedback] = useState("");
  const url = `${window.location.origin}${window.location.pathname}#/cards?compare=${selected.map(card => encodeURIComponent(card.id)).join(",")}`;
  useEffect(() => { setFeedback(""); }, [url]);
  useEffect(() => {
    if (feedback !== "copied") return;
    const timer = setTimeout(() => setFeedback(""), 3500);
    return () => clearTimeout(timer);
  }, [feedback]);

  const share = async () => {
    if (navigator.share) {
      try {
        await navigator.share({ title: "FindMyBest.cards comparison", url });
        return;
      } catch (error) {
        if (error?.name === "AbortError") return;
      }
    }
    try {
      await navigator.clipboard.writeText(url);
      setFeedback("copied");
    } catch {
      setFeedback("manual");
    }
  };

  return <div className="relative">
    <button type="button" onClick={share} aria-label="Share comparison"
      className="flex min-h-11 min-w-11 items-center justify-center gap-2 rounded-xl border bg-white px-3 text-sm font-semibold">
      <Share2 className="h-4 w-4" />{!compact && "Share comparison"}
    </button>
    {feedback && <div role="status" className={`fixed inset-x-3 z-50 mx-auto max-w-md rounded-xl border bg-white p-3 text-sm shadow-lg ${compact ? "bottom-36" : "bottom-4"}`}>
      {feedback === "copied" ? "Comparison link copied" : <div className="flex items-center gap-2">
        <label className="min-w-0 flex-1">Copy this comparison link
          <input autoFocus readOnly value={url} onFocus={event => event.target.select()} className="mt-1 min-h-11 w-full rounded-lg border px-2 text-base" />
        </label>
        <button type="button" onClick={() => setFeedback("")} aria-label="Close link" className="grid h-11 w-11 place-items-center"><X className="h-4 w-4" /></button>
      </div>}
    </div>}
  </div>;
}

export default function ComparisonWorkspace({ cards, selected, loading, error, ownedCardId, onToggle, onOwned, onRetry, resultsFirst = false }) {
  const [editing, setEditing] = useState(false);
  const compact = resultsFirst && !editing && selected.length >= 2;
  useEffect(() => { if (resultsFirst) window.scrollTo(0, 0); }, [resultsFirst]);
  const [query, setQuery] = useState("");
  const [limit, setLimit] = useState(8);
  const searchField = useRef(null);
  const updateQuery = value => { setQuery(value); setLimit(8); };
  const [details, setDetails] = useState({});
  const [detailError, setDetailError] = useState(false);
  const [retry, setRetry] = useState(0);
  const selectedKey = selected.map(card => card.id).join(",");
  useEffect(() => {
    let active = true;
    setDetailError(false);
    if (selectedKey) Promise.all(selectedKey.split(",").map(id => getCard(id))).then(results => {
      if (active) setDetails(Object.fromEntries(results.map(card => [card.id, card])));
    }).catch(() => { if (active) setDetailError(true); });
    return () => { active = false; };
  }, [selectedKey, retry]);
  const fullCards = selected.map(card => details[card.id]).filter(Boolean);
  const matches = query.trim() ? cards.filter(card => !selected.some(item => item.id === card.id) && matchesSearch(`${card.name} ${card.issuer}`, query)) : [];
  const add = id => {
    onToggle(id);
    updateQuery("");
    if (selected.length < 2) searchField.current?.focus();
  };

  return <div className="py-4 sm:py-8">
    {!compact && <div className="mx-auto max-w-2xl text-center">
      <h1 className="font-display text-3xl font-extrabold sm:text-4xl">Which card comes out ahead?</h1>
      <p className="mt-2 text-sm leading-relaxed text-[var(--ciq-ink-soft)]">Choose two or three cards to compare fees, rewards and limits.</p>
    </div>}
    {loading ? <p className="py-12 text-center" role="status">Loading cards…</p>
      : error ? <div className="py-12 text-center" role="alert">We couldn’t load the catalogue. <button type="button" className="min-h-11 px-2 font-bold underline" onClick={onRetry}>Try again</button></div> : <>
      {!compact && <>
        <div className="mx-auto mt-5 max-w-2xl">
          <p role="status" className="mb-2 text-sm font-semibold">{selected.length} of 3 selected{selected.length === 3 && ". Remove a card to choose another."}</p>
          {selected.length < 3 && <section>
            <div className="flex min-h-12 items-center gap-2 rounded-xl border bg-white pl-3 pr-1 focus-within:ring-2 focus-within:ring-[var(--ciq-teal)]">
              <Search aria-hidden="true" className="h-5 w-5 shrink-0 text-[var(--ciq-ink-soft)]" />
              <input ref={searchField} aria-label="Find a card to compare" className="min-w-0 flex-1 bg-transparent text-base outline-none"
                placeholder="Search by card or bank" value={query} onChange={event => updateQuery(event.target.value)}
                onKeyDown={event => {
                  if (event.key === "Escape") updateQuery("");
                  if (event.key === "Enter" && !event.nativeEvent.isComposing && matches.length === 1) add(matches[0].id);
                }} />
              {query && <button type="button" aria-label="Clear comparison search" className="grid h-11 w-11 shrink-0 place-items-center"
                onClick={() => { updateQuery(""); searchField.current?.focus(); }}><X className="h-4 w-4" /></button>}
            </div>
            {query.trim() && <div className="mt-2 rounded-xl border bg-white p-1">
              <p role="status" className="p-2 text-sm text-[var(--ciq-ink-soft)]">{matches.length
                ? `${matches.length} matching card${matches.length === 1 ? "" : "s"}`
                : "No other cards match. Try a different card or bank."}</p>
              {matches.slice(0, limit).map(card => <button type="button" key={card.id} onClick={() => add(card.id)} aria-label={`Add ${card.name} to comparison`}
                className="flex w-full items-center justify-between gap-3 rounded-lg border-t px-3 py-3 text-left hover:bg-violet-50">
                <span className="w-16 shrink-0"><CreditCardVisual card={card} size="thumbnail" /></span>
                <span className="min-w-0 flex-1 [overflow-wrap:anywhere]"><span className="block text-sm font-bold">{card.name}</span><span className="text-xs">{card.issuer}</span></span>
                <Plus className="h-4 w-4 shrink-0" />
              </button>)}
              {matches.length > limit && <button type="button" onClick={() => setLimit(value => value + 8)} className="min-h-11 w-full text-sm font-bold text-[var(--ciq-teal)]">Show more matches</button>}
            </div>}
          </section>}
        </div>
        <section aria-label="Cards selected for comparison" className={`mx-auto mt-4 grid gap-3 ${selected.length === 3 ? "lg:grid-cols-3" : "max-w-3xl sm:grid-cols-2"}`}>
          {selected.map(card => <div key={card.id} className="flex min-w-0 items-start gap-3 rounded-2xl border bg-white p-3">
            <div className="w-16 shrink-0"><CreditCardVisual card={card} size="thumbnail" /></div>
            <div className="min-w-0 flex-1 [overflow-wrap:anywhere]">
              <h2 className="text-sm font-bold">{card.name}</h2>
              <p className="text-xs text-[var(--ciq-ink-soft)]">{card.issuer}</p>
              <button type="button" aria-pressed={ownedCardId === card.id} onClick={() => onOwned(ownedCardId === card.id ? "" : card.id)}
                className="min-h-11 text-left text-xs font-semibold text-[var(--ciq-teal)] underline">{ownedCardId === card.id ? "Your current card ✓" : "Set as my current card"}</button>
            </div>
            <button type="button" aria-label={`Remove ${card.name}`} onClick={() => onToggle(card.id)}
              className="grid h-11 w-11 shrink-0 place-items-center rounded-full border"><X className="h-4 w-4" /></button>
          </div>)}
        </section>
      </>}
      {selected.length >= 2 ? <section className={compact ? "" : "mt-8"}><div className="mb-4 flex flex-wrap items-center justify-between gap-3">{compact ? <h1 className="text-lg font-bold">Compare cards</h1> : <h2 className="text-lg font-bold">Compare cards</h2>}{resultsFirst && <button type="button" onClick={() => { setEditing(!editing); window.scrollTo(0, 0); }} className="ml-auto rounded-full border bg-white px-4 py-2 text-sm font-semibold">{compact ? "Change cards" : "Show comparison"}</button>}<CardShare selected={selected} /></div>{detailError ? <div role="alert" className="rounded-2xl border bg-white p-6">We couldn’t load the full card details. <button type="button" className="font-bold underline" onClick={() => setRetry(value => value + 1)}>Try again</button></div> : fullCards.length === selected.length ? <Compare cards={fullCards} inline showHeading={false} /> : <p role="status" className="p-8 text-center">Loading full comparison…</p>}</section> : <div className="mt-8 rounded-3xl border bg-white px-6 py-12 text-center" style={{ borderColor: "var(--ciq-line)" }}><GitCompare className="mx-auto mb-4 h-8 w-8" style={{ color: "var(--ciq-teal)" }} /><h2 className="text-lg font-bold">{selected.length ? "Add one more card to see the differences" : "Your comparison starts here"}</h2><p className="mt-2 text-sm" style={{ color: "var(--ciq-ink-soft)" }}>Annual fees · Joining fees · Rewards · Travel benefits · Important limits</p></div>}
    </>}
  </div>;
}
