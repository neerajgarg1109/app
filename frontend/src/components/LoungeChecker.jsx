import React, { useEffect, useMemo, useState } from "react";
import CustomerNav from "./CustomerNav";
import Logo from "./HeaderBrand";
import { LOUNGE_RULES_2026, LOUNGE_WINDOW_LABELS, SPEND_WINDOWS } from "../data/loungeRules2026";
import { evaluateLoungeRule, LOUNGE_SPEND_STORAGE_KEY, readSavedLoungeSpends, readSavedWalletIds } from "../utils/loungeCheckerEngine";

const BASE = process.env.PUBLIC_URL || "";
const money = (value) => `₹${Number(value || 0).toLocaleString("en-IN")}`;

export default function LoungeChecker() {
  const embedded = typeof window !== "undefined" && new URLSearchParams(window.location.hash.split("?")[1] || "").get("embedded") === "1";
  const [cards, setCards] = useState([]);
  const [selectedIds, setSelectedIds] = useState([]);
  const [savedWalletIds, setSavedWalletIds] = useState([]);
  const [walletOnly, setWalletOnly] = useState(false);
  const [spends, setSpends] = useState(() => readSavedLoungeSpends());
  const [query, setQuery] = useState("");
  const [issuer, setIssuer] = useState("all");
  const [accessMode, setAccessMode] = useState("domestic");
  const [spendType, setSpendType] = useState("all");
  const [spendWindow, setSpendWindow] = useState("all");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState("");
  const [showAll, setShowAll] = useState(false);

  const syncWallet = () => {
    const ids = readSavedWalletIds().filter(id => cards.some(card => card.id === id));
    setSavedWalletIds(ids);
    setSelectedIds((current) => [...new Set([...current, ...ids])]);
    setNotice(ids.length ? "Wallet synced from this browser." : "No saved wallet cards found. Add cards in My Wallet first.");
  };

  useEffect(() => {
    fetch(`${BASE}/cards-catalog-summary.json`).then((response) => response.ok ? response.json() : Promise.reject(new Error("Could not load cards.")))
      .then((data) => {
        const available = Array.isArray(data) ? data.filter((card) => card.active !== false) : [];
        if (!available.length) throw new Error("Empty catalogue");
        setCards(available);
        const ids = readSavedWalletIds().filter((id) => available.some((card) => card.id === id));
        setSavedWalletIds(ids);
        setSelectedIds(ids);
      })
      .catch(() => setError("Card catalogue did not load. Refresh and try again; saved data remains on this device."))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    try { window.localStorage.setItem(LOUNGE_SPEND_STORAGE_KEY, JSON.stringify(spends)); } catch { /* Continue in memory if storage is unavailable. */ }
  }, [spends]);

  const issuers = useMemo(() => [...new Set(cards.map((card) => card.issuer).filter(Boolean))].sort(), [cards]);
  const rulesById = useMemo(() => new Map([
    ...LOUNGE_RULES_2026.map((rule) => [rule.cardId, rule]),
    ...cards.filter((card) => card.verifiedLoungeTerms).map((card) => [
      card.id, { cardId: card.id, issuer: card.issuer, ...card.verifiedLoungeTerms },
    ]),
  ]), [cards]);
  const matches = useMemo(() => {
    const term = query.trim().toLowerCase();
    return cards.filter((card) => {
      const rule = rulesById.get(card.id);
      const mode = rule?.[accessMode]?.eligible;
      const condition = rule?.[accessMode]?.spend?.type || "verify";
      const matchesWallet = !walletOnly || savedWalletIds.includes(card.id);
      const matchesIssuer = issuer === "all" || card.issuer === issuer;
      const matchesMode = !rule || mode == null || mode === true;
      const matchesSpend = spendType === "all" || condition === spendType;
      const matchesWindow = spendWindow === "all" || rule?.[accessMode]?.spend?.window === spendWindow;
      const matchesQuery = !term || `${card.name} ${card.issuer}`.toLowerCase().includes(term);
      return matchesWallet && matchesIssuer && matchesMode && matchesSpend && matchesWindow && matchesQuery;
    });
  }, [cards, query, issuer, accessMode, spendType, spendWindow, walletOnly, savedWalletIds, rulesById]);

  const visibleCards = showAll ? matches : matches.slice(0, 30);
  const resetFilters = () => {
    setQuery("");
    setIssuer("all");
    setSpendType("all");
    setSpendWindow("all");
    setWalletOnly(false);
    setShowAll(false);
    setNotice("");
  };

  const selectedCards = useMemo(() => {
    const ids = walletOnly ? selectedIds.filter(id => savedWalletIds.includes(id)) : selectedIds;
    return ids.map((id) => cards.find((card) => card.id === id)).filter(Boolean);
  }, [cards, selectedIds, savedWalletIds, walletOnly]);

  const toggleCard = (id) => setSelectedIds((current) => current.includes(id) ? current.filter((value) => value !== id) : [...current, id]);
  const setSpend = (windowId, value) => setSpends((current) => ({ ...current, [windowId]: value === "" ? "" : Math.max(0, Math.min(100_000_000, Number(value) || 0)) }));

  return <div className={embedded ? "ciq-shell pb-4" : "ciq-shell min-h-screen"} data-testid="lounge-checker">
    {!embedded && <header className="ciq-container ciq-container--wide py-5"><Logo size="md" /></header>}
    {!embedded && <CustomerNav />}
    <main className={`ciq-container ciq-container--wide ${embedded ? "pb-2" : "pb-12"}`}>
      <section className={`mx-auto max-w-5xl rounded-3xl border bg-white p-5 sm:p-8 ${embedded ? "" : "shadow-sm"}`} style={{ borderColor: "var(--ciq-line)" }}>
        <div className="flex flex-wrap items-start justify-between gap-4">{!embedded && <div><p className="text-xs font-bold uppercase tracking-[.18em]" style={{ color: "var(--ciq-teal)" }}>Lounge planning tool · 2026</p><h1 className="mt-2 font-display text-3xl font-black sm:text-4xl" style={{ color: "var(--ciq-ink)" }}>Lounge access &amp; spend checker</h1><p className="mt-3 max-w-3xl text-sm leading-6" style={{ color: "var(--ciq-ink-soft)" }}>Check a card’s published lounge quota and any spend gate against the issuer-defined spend window. Rules absent from our verified dataset stay marked for issuer confirmation.</p></div>}<a target="_top" href={`${BASE}/wallet-picker/`} className="rounded-xl border px-4 py-2 text-sm font-bold" style={{ borderColor: "var(--ciq-line)" }}>Open My Wallet</a></div>
        {!embedded && <div className="mt-5 rounded-2xl border p-4 text-sm" style={{ borderColor: "var(--ciq-line)", background: "#f3f5f9" }}><strong>Private on this device:</strong> saved card IDs and spend inputs use your browser’s localStorage. Nothing is sent to our server. Confirm the lounge terminal accepts your card and allow time for eligible transactions to settle before flying.</div>}

        <section className="mt-6 rounded-2xl border p-4 sm:p-5" style={{ borderColor: "var(--ciq-line)" }} aria-labelledby="lounge-spend-title">
          <div className="flex flex-wrap items-center justify-between gap-3"><div><h2 id="lounge-spend-title" className="font-display text-lg font-extrabold">Spend by issuer window</h2><p className="text-xs" style={{ color: "var(--ciq-ink-soft)" }}>Enter spend separately for the windows below; only each card’s matching window is applied.</p></div></div>
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{SPEND_WINDOWS.map((window) => <label key={window.id} className="text-sm font-semibold">{window.label}<div className="mt-1 flex items-center rounded-xl border bg-white px-3" style={{ borderColor: "var(--ciq-line)" }}><span>₹</span><input aria-label={`${window.label} spend`} type="number" min="0" max="100000000" value={spends[window.id] ?? ""} onChange={(event) => setSpend(window.id, event.target.value)} className="min-w-0 flex-1 border-0 px-2 py-2 outline-none" placeholder="0" /></div></label>)}</div>
        </section>

        <section className="mt-6" aria-labelledby="lounge-card-filter-title">
          <div className="flex flex-wrap items-center justify-between gap-3"><h2 id="lounge-card-filter-title" className="font-display text-lg font-extrabold">Choose cards to check</h2><div className="flex flex-wrap gap-2"><button type="button" disabled={loading || !!error} onClick={syncWallet} className="rounded-xl border px-3 py-2 text-xs font-bold" style={{ borderColor: "var(--ciq-line)" }}>Sync My Wallet</button><label className="flex items-center gap-2 rounded-xl border px-3 py-2 text-xs font-bold" style={{ borderColor: "var(--ciq-line)" }}><input type="checkbox" checked={walletOnly} onChange={(event) => setWalletOnly(event.target.checked)} /> My Saved Wallet</label></div></div>
          <div className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            <input type="search" aria-label="Search cards" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search any card or issuer" className="rounded-xl border bg-white px-3 py-2 text-sm" style={{ borderColor: "var(--ciq-line)" }} />
            <select aria-label="Filter by bank" value={issuer} onChange={(event) => setIssuer(event.target.value)} className="rounded-xl border bg-white px-3 py-2 text-sm" style={{ borderColor: "var(--ciq-line)" }}><option value="all">All banks</option>{issuers.map((name) => <option key={name}>{name}</option>)}</select>
            <select aria-label="Filter by lounge access mode" value={accessMode} onChange={(event) => setAccessMode(event.target.value)} className="rounded-xl border bg-white px-3 py-2 text-sm" style={{ borderColor: "var(--ciq-line)" }}><option value="domestic">Domestic lounges</option><option value="international">International lounges</option></select>
            <select aria-label="Filter by spend condition" value={spendType} onChange={(event) => setSpendType(event.target.value)} className="rounded-xl border bg-white px-3 py-2 text-sm" style={{ borderColor: "var(--ciq-line)" }}><option value="all">All spend conditions</option><option value="none">No spend required</option><option value="required">Spend-gated</option><option value="verify">Verify on issuer terms</option></select>
            <select aria-label="Filter by spend window" value={spendWindow} onChange={(event) => setSpendWindow(event.target.value)} className="rounded-xl border bg-white px-3 py-2 text-sm" style={{ borderColor: "var(--ciq-line)" }}><option value="all">All spend windows</option>{SPEND_WINDOWS.map((window) => <option key={window.id} value={window.id}>{window.label}</option>)}</select>
          </div>
          {notice && <p role="status" className="mt-2 text-sm">{notice}</p>}
          <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-sm">
            <p role="status">{loading ? "Loading cards…" : error || (matches.length
              ? `Showing ${visibleCards.length} of ${matches.length} · ${selectedCards.length} selected`
              : walletOnly && !savedWalletIds.length ? "Your wallet is empty. Turn off My Saved Wallet to browse cards." : "No cards match these filters. Try another card, bank or lounge type.")}</p>
            {(query || walletOnly || issuer !== "all" || spendType !== "all" || spendWindow !== "all") && <button type="button" onClick={resetFilters} className="py-2 font-semibold underline">Clear filters</button>}
          </div>
          <div className="mt-3 grid max-h-72 gap-2 overflow-y-auto sm:grid-cols-2">{visibleCards.map((card) => <label key={card.id} className="flex cursor-pointer items-start gap-3 rounded-xl border p-3 text-sm" style={{ borderColor: selectedIds.includes(card.id) ? "var(--ciq-teal)" : "var(--ciq-line)" }}><input type="checkbox" checked={selectedIds.includes(card.id)} onChange={() => toggleCard(card.id)} /><span><strong>{card.name}</strong><span className="block text-xs" style={{ color: "var(--ciq-ink-soft)" }}>{card.issuer} · {rulesById.has(card.id) ? (rulesById.get(card.id)[accessMode]?.spend?.type || "verify") : "lounge terms not yet verified"}</span></span></label>)}</div>
          {matches.length > 30 && <button type="button" className="mt-2 py-2 text-sm font-semibold underline" onClick={() => setShowAll(!showAll)}>{showAll ? "Show fewer cards" : `Show all ${matches.length} matches`}</button>}
        </section>

        <section className="mt-7" aria-labelledby="lounge-results-title"><h2 id="lounge-results-title" className="font-display text-xl font-extrabold">Eligibility estimate</h2>{!selectedCards.length ? <p className="mt-3 rounded-xl border p-4 text-sm" style={{ borderColor: "var(--ciq-line)" }}>Choose a card above or sync saved cards from <a className="font-bold underline" target="_top" href={`${BASE}/wallet-picker/`}>My Wallet</a>.</p> : <div className="mt-3 grid gap-3">{selectedCards.map((card) => {
          const rule = rulesById.get(card.id);
          const result = evaluateLoungeRule(rule, spends, accessMode);
          const access = rule?.[accessMode];
          return <article key={card.id} className="rounded-2xl border p-4" style={{ borderColor: "var(--ciq-line)" }}><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="text-xs font-semibold" style={{ color: "var(--ciq-ink-soft)" }}>{card.issuer}</p><h3 className="font-display text-lg font-extrabold">{card.name}</h3></div><span className="rounded-full px-3 py-1 text-xs font-extrabold" style={{ color: result.status === "unlocked" ? "#0862d0" : result.status === "locked" ? "#9a4a00" : "#4f5662", background: result.status === "unlocked" ? "#e8f1fd" : result.status === "locked" ? "#fff3df" : "#f3f5f9" }}>{result.label}</span></div>
            <div className="mt-3 grid gap-2 text-sm sm:grid-cols-2"><p><strong>Access:</strong> {access?.eligible === false ? "Not listed" : access?.eligible == null ? "Confirm for this mode" : access?.visits || "Quota not specified in the source"}</p><p><strong>Spend window:</strong> {access?.spend?.type === "none" ? "No spend test listed" : LOUNGE_WINDOW_LABELS[access?.spend?.window] || "Confirm with issuer"}{access?.spend?.amount ? ` · ${money(access.spend.amount)} required` : ""}</p><p><strong>Entry method:</strong> {access?.access || "Confirm card and network conditions"}</p><p><strong>Guest/add-on:</strong> {rule?.guestNotes || "Guest and add-on rules not confirmed; check issuer terms."}</p></div>
            {rule?.newCardWaiver && <p className="mt-2 text-sm"><strong>New card:</strong> {rule.newCardWaiver}</p>}
            <p className="mt-2 text-xs leading-5" style={{ color: "var(--ciq-ink-soft)" }}>{result.note}</p>
            <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm font-bold"><button type="button" className="py-2 underline" aria-label={`Remove ${card.name} from this check`} onClick={() => toggleCard(card.id)}>Remove from check</button><a className="underline" target="_top" href={`${BASE}/cards/${encodeURIComponent(card.id)}/`}>View {card.name} card page</a><a className="underline" target="_top" href={`${BASE}/wallet-picker/`}>Edit saved wallet</a>{rule?.sources?.slice(0, 2).map((source) => <a key={source} className="underline" href={source} target="_blank" rel="noopener noreferrer">Issuer terms ↗</a>)}</div>
          </article>;
        })}</div>}</section>
        {!embedded && <section className="mt-6 rounded-2xl border p-4 text-sm leading-6" style={{ borderColor: "var(--ciq-line)" }}><h2 className="font-display font-extrabold">How to use this estimate</h2><p className="mt-1">An “Unlocked” result means the rule data and spend you entered meet the published gate; it does not guarantee entry. Some issuer programmes apply quotas, card-network validation, lounge participation, guest fees and settlement cut-offs. If a window, quota or spend amount is not confirmed, the checker says so instead of guessing.</p><p className="mt-2"><a target="_top" href={`${BASE}/calculator/`}>Estimate card value after fees</a> · <a target="_top" href={`${BASE}/reward-calculator/`}>Compare reward points</a> · <a target="_top" href={`${BASE}/mcc-checker/`}>Check merchant category rules</a> · <a target="_top" href={`${BASE}/wallet-picker/`}>Pick from your saved wallet</a> · <a target="_top" href={`${BASE}/methodology/`}>Research methodology</a></p></section>}
      </section>
    </main>
  </div>;
}
