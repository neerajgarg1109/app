import React, { useEffect, useMemo, useState } from "react";
import { ArrowLeft, Download, Search, ShieldCheck, Wallet, Upload } from "lucide-react";
import { Link } from "react-router-dom";
import CustomerNav from "./CustomerNav";
import Logo from "./HeaderBrand";
import {
  evaluateWallet,
  exportWalletJson,
  parseWalletJson,
  safeLoadWallet,
  SPEND_SCENARIOS,
  WALLET_STORAGE_KEY,
} from "../utils/walletPickerEngine";

const BASE = process.env.PUBLIC_URL || "";
const money = (value) => {
  const amount = Number(value) || 0;
  return amount < 0 ? `−₹${Math.abs(amount).toLocaleString("en-IN", { maximumFractionDigits: 2 })}` : `₹${amount.toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
};

const PRESETS = [
  { id: "cashback", label: "Cashback Starter", tags: ["cashback", "online"], fallback: ["sbi-cashback-sbi", "axis-axis-bank-ace-credit-card"] },
  { id: "travel", label: "Travel & Lounge Mix", tags: ["travel", "lounge"], fallback: ["sbi-elite", "hdfc-regalia-gold-credit-card"] },
  { id: "upi", label: "UPI & Shopping Stack", tags: ["upi", "shopping", "online"], fallback: ["icici-amazon-pay-credit-card", "hdfc-tata-neu-infinity"] },
];

export default function WalletPicker() {
  const embedded = typeof window !== "undefined" && new URLSearchParams(window.location.hash.split("?")[1] || "").get("embedded") === "1";
  const [cards, setCards] = useState([]);
  const [wallet, setWallet] = useState({ cards: [] });
  const [ready, setReady] = useState(false);
  const [catalogLoaded, setCatalogLoaded] = useState(false);
  const [query, setQuery] = useState("");
  const [showAll, setShowAll] = useState(false);
  const [scenario, setScenario] = useState("online");
  const [mcc, setMcc] = useState("");
  const [amount, setAmount] = useState("5000");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [result, setResult] = useState(null);

  useEffect(() => {
    let active = true;
    // This is a public static catalogue GET. Wallet selections and spend values stay local.
    fetch(`${BASE}/cards-catalog-summary.json`).then((response) => response.ok ? response.json() : []).then((data) => {
      if (!active) return;
      const available = Array.isArray(data) ? data.filter((card) => card.active !== false) : [];
      // Never overwrite a saved wallet when the catalogue request returns no usable cards.
      if (!available.length) throw new Error("Card catalogue unavailable");
      setCards(available);
      setCatalogLoaded(true);
      const stored = safeLoadWallet();
      const known = new Set(available.map((card) => card.id));
      setWallet({ cards: stored.cards.filter((entry) => known.has(entry.cardId)).slice(0, 30) });
      setReady(true);
    }).catch(() => {
      if (active) { setError("The public card catalogue could not load. Please refresh and try again."); setReady(true); }
    });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!ready || !catalogLoaded) return;
    try { window.localStorage.setItem(WALLET_STORAGE_KEY, exportWalletJson(wallet)); }
    catch { setNotice("Browser storage is unavailable. Your wallet works for this visit; export a JSON backup before closing the tab."); }
  }, [ready, catalogLoaded, wallet]);

  const selectedIds = wallet.cards.map((entry) => entry.cardId);
  const usageByCard = useMemo(() => Object.fromEntries(wallet.cards.map((entry) => [entry.cardId, entry])), [wallet.cards]);
  const matches = useMemo(() => {
    const term = query.trim().toLowerCase();
    return cards.filter((card) => !term || `${card.name} ${card.issuer} ${(card.bestFor || []).join(" ")}`.toLowerCase().includes(term));
  }, [cards, query]);
  const visible = showAll ? matches : matches.slice(0, 30);
  const scenarioValue = /^\d{4}$/.test(mcc.trim()) ? mcc.trim() : scenario;

  const toggleCard = (cardId) => {
    setWallet((current) => ({ cards: current.cards.some((entry) => entry.cardId === cardId)
      ? current.cards.filter((entry) => entry.cardId !== cardId)
      : current.cards.length < 30 ? [...current.cards, { cardId, monthlySpendUsed: 0, quarterlySpendUsed: 0, annualSpendUsed: 0 }] : current.cards }));
    setResult(null);
    setError("");
  };

  const applyPreset = (preset) => {
    const eligible = (card) => card.active !== false && card.applicationsOpen !== false && card.applicationsOpen !== null && card.recommendationEligible !== false;
    const byTags = cards.filter((card) => eligible(card) && preset.tags.some((tag) => (card.bestFor || []).includes(tag)))
      .sort((a, b) => (a.annualFeeAmount || 0) - (b.annualFeeAmount || 0)).slice(0, 5);
    const ids = byTags.length ? byTags.map((card) => card.id) : preset.fallback.filter((id) => cards.some((card) => card.id === id && eligible(card)));
    const additions = ids.filter(id => !selectedIds.includes(id)).slice(0, 30 - selectedIds.length);
    if (additions.length) {
      setWallet({ cards: [...wallet.cards, ...additions.map(cardId => ({ cardId, monthlySpendUsed: 0, quarterlySpendUsed: 0, annualSpendUsed: 0 }))] });
      setResult(null);
    }
    setError("");
    setNotice(additions.length ? `Added ${additions.length} from ${preset.label}. Your other cards and spend entries are unchanged.` : "No more cards to add from this preset.");
  };

  const invalidate = () => {
    setResult(null);
    setError("");
  };
  const updateUsage = (cardId, key, value) => {
    invalidate();
    setWallet((current) => ({ cards: current.cards.map((entry) => entry.cardId === cardId ? { ...entry, [key]: value } : entry) }));
  };

  const evaluate = (event) => {
    event.preventDefault();
    const spend = Number(amount);
    if (!selectedIds.length) { setError("Add at least one card you hold before comparing this spend."); return; }
    if (mcc && mcc.length !== 4) { setError("Enter all four MCC digits or clear the code to use the category."); return; }
    if (!Number.isFinite(spend) || spend <= 0 || spend > 10_000_000) { setError("Enter a spend amount greater than ₹0 and no more than ₹1 crore."); return; }
    setError("");
    setResult(evaluateWallet({ cards, selectedIds, amount: spend, scenario: scenarioValue, usageByCard }));
  };

  const downloadBackup = () => {
    try {
      const blob = new Blob([exportWalletJson(wallet)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url; anchor.download = "findmybest-wallet.json"; anchor.click();
      URL.revokeObjectURL(url);
      setNotice("Wallet JSON backup downloaded to this device.");
    } catch { setError("The browser could not create a download. Check your download settings and try again."); }
  };

  const importBackup = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    try {
      if (file.size > 200_000) throw new Error("Wallet backup must be smaller than 200 KB.");
      const imported = parseWalletJson(await file.text(), cards);
      setWallet(imported); setResult(null); setError(""); setNotice("Wallet restored from your JSON backup.");
    } catch (importError) { setError(importError.message || "Could not import this wallet file."); }
  };

  const results = result?.ranked || [];
  const cardName = (id) => cards.find((card) => card.id === id)?.name || id;

  return <div className={embedded ? "ciq-shell pb-4" : "ciq-shell min-h-screen pb-12"}>
    {!embedded && <header className="ciq-container ciq-container--wide flex items-center justify-between py-5"><Logo size="md" /><Link to="/" className="rounded-full border bg-white px-3 py-2 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)" }}><ArrowLeft className="mr-1 inline h-4 w-4" /> Home</Link></header>}
    {!embedded && <CustomerNav />}
    <main className="ciq-container max-w-5xl">
      {!embedded && <section className="pt-5 text-center"><span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl text-white" style={{ background: "var(--ciq-teal-600)" }}><Wallet className="h-6 w-6" /></span><p className="mt-4 text-xs font-bold uppercase tracking-wider" style={{ color: "var(--ciq-teal)" }}>Your cards, your choice</p><h1 className="mt-2 font-display text-3xl font-extrabold">My Wallet: Best Card for This Spend</h1><p className="mx-auto mt-2 max-w-2xl text-sm" style={{ color: "var(--ciq-ink-soft)" }}>Choose cards you already hold, enter a purchase, and compare an illustrative reward estimate with fees, caps and issuer watchouts.</p></section>}

      {!embedded && <aside className="mt-6 flex gap-3 rounded-2xl border p-4" style={{ borderColor: "#e5e8ef", background: "#f3f5f9" }}><ShieldCheck className="mt-0.5 h-5 w-5 shrink-0" style={{ color: "#0862d0" }} /><p className="text-sm"><strong>Private by design:</strong> Your wallet selection stays in your browser (localStorage). Nothing is sent to a server. Only the public card catalogue is loaded to show current card details.</p></aside>}

      <section className={`${embedded ? "mt-1" : "mt-5"} rounded-3xl border bg-white p-5`} style={{ borderColor: "var(--ciq-line)" }}>
        <div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-display text-xl font-extrabold">Build your wallet</h2><p className="mt-1 text-sm" style={{ color: "var(--ciq-ink-soft)" }}>Choose up to 30 cards. Your choices stay on this device.</p></div><div className="flex flex-wrap gap-2"><button type="button" disabled={!catalogLoaded || !wallet.cards.length} onClick={downloadBackup} className="inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-semibold"><Download className="h-4 w-4" /> Export Wallet JSON</button><label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2 text-sm font-semibold focus-within:ring-2"><Upload className="h-4 w-4" /> Import Wallet JSON<input disabled={!catalogLoaded} aria-label="Import Wallet JSON" type="file" accept="application/json,.json" className="sr-only" onChange={importBackup} /></label></div></div>
        <p className="mt-4 text-sm font-bold">Add sample cards to your wallet</p>
        <div className="mt-2 flex flex-wrap gap-2">{PRESETS.map((preset) => <button key={preset.id} type="button" disabled={!catalogLoaded || wallet.cards.length >= 30} onClick={() => applyPreset(preset)} className="rounded-full border px-3 py-2 text-sm font-semibold disabled:opacity-50" style={{ borderColor: "var(--ciq-line)" }}>{preset.label}</button>)}</div>
        <label className="mt-4 flex items-center gap-2 rounded-xl border px-3 py-2.5"><Search className="h-4 w-4" /><input type="search" aria-label="Find a card to add" value={query} onChange={(event) => { setQuery(event.target.value); setShowAll(false); }} placeholder="Search card name or issuer" className="min-w-0 flex-1 outline-none" style={{ borderColor: "var(--ciq-line)" }} /></label>
        {notice && <p className="mt-3 text-sm" role="status">{notice}</p>}
        {catalogLoaded && <p role="status" className="mt-2 text-sm">
          {matches.length ? `Showing ${visible.length} of ${matches.length} · ${selectedIds.length} selected` : "No cards found. Try another name or bank."}
          {selectedIds.length === 30 && " Wallet full. Remove a card to add another."}
        </p>}
        <div className="mt-3 grid max-h-64 gap-2 overflow-y-auto sm:grid-cols-2">{visible.map((card) => <label key={card.id} className="flex cursor-pointer items-start gap-3 rounded-xl border p-3 text-sm" style={{ borderColor: selectedIds.includes(card.id) ? "var(--ciq-teal-600)" : "var(--ciq-line)" }}><input type="checkbox" checked={selectedIds.includes(card.id)} onChange={() => toggleCard(card.id)} disabled={!selectedIds.includes(card.id) && wallet.cards.length >= 30} /><span><strong>{card.name}</strong><span className="block text-xs" style={{ color: "var(--ciq-ink-soft)" }}>{card.issuer} · {card.rewardLine}</span></span></label>)}</div>
        {matches.length > 30 && <button type="button" className="mt-2 py-2 text-sm font-semibold underline" onClick={() => setShowAll(!showAll)}>{showAll ? "Show fewer cards" : `Show all ${matches.length} matches`}</button>}
        {!cards.length && <p className="mt-3 text-sm" role="status">{ready ? "Card catalogue unavailable." : "Loading the public card catalogue…"}</p>}
        {wallet.cards.length > 0 && <div className="mt-5"><h3 className="font-display font-bold">Your wallet · {wallet.cards.length} cards</h3><div className="mt-2 grid gap-3 md:grid-cols-2">{wallet.cards.map((entry) => <article key={entry.cardId} className="rounded-xl border p-3" style={{ borderColor: "var(--ciq-line)" }}><div className="flex items-center justify-between gap-2"><strong className="text-sm">{cardName(entry.cardId)}</strong><button type="button" onClick={() => toggleCard(entry.cardId)} aria-label={`Remove ${cardName(entry.cardId)}`} className="px-2 py-2 text-sm font-semibold underline">Remove</button></div><div className="mt-2 grid gap-2 sm:grid-cols-3"><label className="text-xs">Spend used this month<input aria-label={`${cardName(entry.cardId)} spend used this month`} type="number" min="0" max="10000000" value={entry.monthlySpendUsed ?? 0} onChange={(event) => updateUsage(entry.cardId, "monthlySpendUsed", event.target.value)} className="mt-1 w-full rounded-lg border px-2 py-1.5" /></label><label className="text-xs">Spend used this quarter<input aria-label={`${cardName(entry.cardId)} spend used this quarter`} type="number" min="0" max="10000000" value={entry.quarterlySpendUsed ?? 0} onChange={(event) => updateUsage(entry.cardId, "quarterlySpendUsed", event.target.value)} className="mt-1 w-full rounded-lg border px-2 py-1.5" /></label><label className="text-xs">Spend used this year<input aria-label={`${cardName(entry.cardId)} spend used this year`} type="number" min="0" max="100000000" value={entry.annualSpendUsed ?? 0} onChange={(event) => updateUsage(entry.cardId, "annualSpendUsed", event.target.value)} className="mt-1 w-full rounded-lg border px-2 py-1.5" /></label></div></article>)}</div></div>}
      </section>

      <form onSubmit={evaluate} className="mt-5 rounded-3xl border bg-white p-5" style={{ borderColor: "var(--ciq-line)" }}><h2 className="font-display text-xl font-extrabold">What are you paying for?</h2><div className="mt-4 grid gap-4 md:grid-cols-3"><label className="text-sm font-semibold">Spend amount (₹)<input aria-label="Spend amount in rupees" type="number" min="1" max="10000000" step="0.01" value={amount} onChange={(event) => { invalidate(); setAmount(event.target.value); }} className="mt-1 w-full rounded-xl border px-3 py-2.5" /></label><label className="text-sm font-semibold">Category<select aria-label="Spend category" disabled={Boolean(mcc)} value={scenario} onChange={(event) => { invalidate(); setScenario(event.target.value); }} className="mt-1 w-full rounded-xl border px-3 py-2.5">{SPEND_SCENARIOS.map((item) => <option value={item.id} key={item.id}>{item.label}</option>)}</select></label><label className="text-sm font-semibold">Optional MCC code<input aria-label="Optional four-digit MCC" inputMode="numeric" maxLength="4" value={mcc} onChange={(event) => { invalidate(); setMcc(event.target.value.replace(/\D/g, "").slice(0, 4)); }} placeholder="e.g. 5411" className="mt-1 w-full rounded-xl border px-3 py-2.5" /></label></div><p className="mt-2 text-xs" style={{ color: "var(--ciq-ink-soft)" }}>Enter a full MCC to override the category. Clear the code to choose a category again. For caps and fee waivers, use the spend fields above. MCC/category exclusions and surcharge amounts depend on issuer terms.</p><button disabled={!catalogLoaded} className="ciq-primary-gradient mt-4 w-full rounded-2xl py-3 font-semibold text-white">Find the best card for this spend</button></form>

      {error && <p className="mt-4 rounded-xl bg-rose-50 p-3 text-sm text-rose-800" role="alert">{error}</p>}
      {result && <section className="mt-5" aria-live="polite"><h2 className="font-display text-xl font-extrabold">{results[0]?.rate > 0 ? "Best match" : "Wallet estimates"} for {money(amount)} · {results[0]?.scenario}</h2><p className="mt-1 text-xs" style={{ color: "var(--ciq-ink-soft)" }}>Illustrative ranking uses catalogue reward text and available fee/cap fields. Net value subtracts the full annual fee plus 18% GST unless the entered annual spend reaches a listed fee-waiver threshold.</p>
        {results.length ? <div className="mt-3 space-y-3">{results.map((item, index) => <article key={item.card.id} className="rounded-2xl border bg-white p-4" style={{ borderColor: index === 0 ? "var(--ciq-teal-600)" : "var(--ciq-line)" }}><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="text-xs font-bold uppercase" style={{ color: "var(--ciq-ink-soft)" }}>{item.rate <= 0 ? "Reward rate unavailable" : index === 0 ? "Top card in your wallet" : `#${index + 1} in your wallet`}</p><h3 className="mt-1 font-display text-lg font-extrabold">{item.card.name}</h3><p className="text-xs">{item.card.issuer} · {item.card.rewardLine}</p></div><div className="text-right text-sm"><p>Gross reward estimate <strong>{item.rate > 0 ? money(item.grossRewardValue) : "Unavailable"}</strong></p><p>Net after annual fee + GST <strong>{item.rate > 0 ? money(item.netValue) : "Not estimated"}</strong></p><p className="text-xs">Annual ownership fee counted: {money(item.annualFee)}</p></div></div><p className="mt-2 text-xs" style={{ color: "var(--ciq-ink-soft)" }}>{item.estimateNote}</p>{item.alerts.length > 0 && <ul className="mt-2 list-disc space-y-1 pl-5 text-xs">{item.alerts.map((alert) => <li key={alert}>{alert}</li>)}</ul>}<p className="mt-3 text-xs"><a className="font-semibold underline" target="_top" href={`${BASE}/cards/${encodeURIComponent(item.card.id)}/`}>Review {item.card.name} fees, terms and exclusions</a></p></article>)}</div> : <p className="mt-3 rounded-xl border p-4 text-sm">Add a card to your wallet to see a ranked estimate.</p>}
        {result.considerAdding && <article className="mt-4 rounded-2xl border p-4" style={{ background: "#e8f1fd", borderColor: "#c5d6f0" }}><p className="text-xs font-bold uppercase" style={{ color: "#0862d0" }}>Consider adding</p><h3 className="mt-1 font-display font-extrabold">{result.considerAdding.card.name}</h3><p className="mt-1 text-sm">Gross estimate {money(result.considerAdding.grossRewardValue)} · net after annual fee {money(result.considerAdding.netValue)}</p><p className="mt-1 text-xs">This card is not in your wallet. Catalogue rates and exclusions may not cover every merchant or transaction route.</p><div className="mt-2 flex gap-3 text-xs"><button type="button" disabled={wallet.cards.length >= 30} onClick={() => toggleCard(result.considerAdding.card.id)} className="font-semibold underline">Add to wallet</button><a target="_top" href={`${BASE}/cards/${encodeURIComponent(result.considerAdding.card.id)}/`} className="font-semibold underline">Review card terms</a></div></article>}
      </section>}
      {!embedded && <section className="mt-5 rounded-2xl border p-4 text-sm leading-relaxed" style={{ borderColor: "var(--ciq-line)" }}><h2 className="font-display font-extrabold">How these estimates work</h2><p className="mt-1">Where catalogue data provides an explicit cashback or points rate, the picker estimates gross rewards for the entered purchase. Points use an illustrative ₹0.25 per point. Annual fees include 18% GST; a listed fee-waiver threshold is applied only when your entered year-to-date spend reaches it. Reward caps use the spend you entered as a rough prior-spend proxy. Unknown rates, MCC treatment and surcharge amounts are not invented; check each issuer’s current MITC.</p><p className="mt-2"><a target="_top" href={`${BASE}/calculator/`}>Estimate annual card value</a> · <a target="_top" href={`${BASE}/reward-calculator/`}>Compare points and transfer values</a> · <a target="_top" href={`${BASE}/mcc-checker/`}>Check a merchant MCC or QR payload</a> · <a target="_top" href={`${BASE}/lounge-checker/`}>Check lounge access and spend criteria</a> · <a target="_top" href={`${BASE}/methodology/`}>Read our methodology</a></p></section>}
    </main>
  </div>;
}
