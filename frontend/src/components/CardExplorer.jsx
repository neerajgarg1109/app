import CreditCardVisual from "./CreditCardVisual";
import React, { useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, Check, GitCompare, Loader2, Search, X } from "lucide-react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { getCard, getCards, trackApplyClick } from "../api";
import { recordProductEvent } from "../productAnalytics";
import Logo from "./HeaderBrand";
import CardDetails from "./CardDetails";
import CARD_CATEGORIES from "../data/cardCategories.json";
import { matchesCategory } from "../utils/categoryMatch";
import CustomerNav from "./CustomerNav";
import ComparisonWorkspace, { CardShare, matchesSearch } from "./ComparisonWorkspace";

const PAGE_SIZE = 24;
const POPULAR_CATEGORIES = [
  ["cashback", "Cashback"], ["travel", "Travel"], ["domestic-lounge", "Lounge"], ["lifetime-free", "Lifetime free"],
  ["fuel", "Fuel"], ["rupay-upi", "UPI / RuPay"], ["secured", "Secured"], ["premium", "Premium"],
];

function getSavedItem(key) {
  try { return localStorage.getItem(key); } catch { return null; }
}

function uniqueIds(ids) {
  return Array.isArray(ids) ? [...new Set(ids.filter(id => typeof id === "string" && id))].slice(0, 3) : [];
}

function savedSelection() {
  try { return uniqueIds(JSON.parse(getSavedItem("ciq_compare_cards"))); } catch { return []; }
}

export default function CardExplorer() {
  const { cardId } = useParams();
  const navigate = useNavigate();
  const [cards, setCards] = useState([]);
  const [selectedCard, setSelectedCard] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailRetry, setDetailRetry] = useState(0);
  const [detailError, setDetailError] = useState(false);
  const detailDialog = useRef(null);
  const searchField = useRef(null);
  const [query, setQuery] = useState("");
  const initialFilters = hashFilters();
  const [, setRouteVersion] = useState(0);
  const comparisonMode = initialFilters.mode === "compare" || Boolean(initialFilters.compare);
  useEffect(() => { const update = () => setRouteVersion(value => value + 1); window.addEventListener("hashchange", update); return () => window.removeEventListener("hashchange", update); }, []);
  const [issuer, setIssuer] = useState(initialFilters.issuer || "all");
  const [category, setCategory] = useState(initialFilters.category || "all");
  const [visible, setVisible] = useState(PAGE_SIZE);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [retry, setRetry] = useState(0);
  const retryCatalogue = () => setRetry(value => value + 1);
  const linked = useMemo(() => uniqueIds((initialFilters.compare || "").split(",").map(id => id.trim())), [initialFilters.compare]);
  const [compareIds, setCompareIds] = useState(() => linked.length >= 2 ? linked : savedSelection());
  const [ownedCardId, setOwnedCardId] = useState(() => getSavedItem("ciq_owned_card") || "");

  useEffect(() => {
    if (linked.length >= 2) setCompareIds(linked);
  }, [linked]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(false);
    // Category filters need the issuer highlights and exclusions omitted by the summary API.
    getCards({ full: true }).then(data => {
      if (!active) return;
      if (!Array.isArray(data) || !data.length) setError(true);
      else setCards(data);
    }).catch(() => { if (active) setError(true); }).finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [retry]);

  useEffect(() => {
    let active = true;
    setSelectedCard(null);
    setDetailError(false);
    if (!cardId) return () => { active = false; };
    setDetailLoading(true);
    getCard(cardId)
      .then((card) => { if (active) setSelectedCard(card); })
      .catch(error => { if (active) setDetailError(error?.response?.status !== 404); })
      .finally(() => { if (active) setDetailLoading(false); });
    return () => { active = false; };
  }, [cardId, detailRetry]);

  useEffect(() => {
    const dialog = detailDialog.current;
    if (!dialog) return;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    dialog.showModal?.();
    return () => {
      dialog.close?.();
      document.body.style.overflow = previousOverflow;
    };
  }, [cardId]);

  const issuers = useMemo(() => [...new Set(cards.map((card) => card.issuer).filter(Boolean))].sort(), [cards]);
  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase();
    const matches = cards.filter((card) => {
      if (issuer !== "all" && card.issuer !== issuer) return false;
      if (category !== "all" && !matchesCategory(card, category)) return false;
      if (!needle) return true;
      const editorial = card.editorial || {};
      const searchable = [card.name, card.issuer, card.network, card.rewardLine, editorial.summary, editorial.verdict, ...(editorial.idealFor || []), ...(card.bestFor || []), ...(card.highlights || [])].join(" ");
      return matchesSearch(searchable, needle);
    });
    return initialFilters.sort === "recent" ? matches.sort((a, b) => String(b.verifiedOn || "").localeCompare(String(a.verifiedOn || ""))) : matches;
  }, [cards, issuer, category, query, initialFilters.sort]);
  const selected = cardId ? selectedCard : null;
  const compareCards = useMemo(() => compareIds.map(id => cards.find(card => card.id === id)).filter(Boolean), [cards, compareIds]);
  const availableCategories = useMemo(() => CARD_CATEGORIES.filter(item => item.id === category || cards.some(card => matchesCategory(card, item.id))), [cards, category]);
  const filtersActive = Boolean(query || category !== "all" || issuer !== "all");
  const resetFilters = () => {
    setQuery("");
    setIssuer("all");
    setCategory("all");
    searchField.current?.focus();
  };

  useEffect(() => { setVisible(PAGE_SIZE); }, [query, issuer, category]);
  useEffect(() => { setIssuer(initialFilters.issuer || "all"); }, [initialFilters.issuer]);
  useEffect(() => { setCategory(initialFilters.category || "all"); }, [initialFilters.category]);
  useEffect(() => {
    if (!cards.length) return;
    // A deleted card must not occupy a slot or change what a shared link compares.
    if (compareCards.length !== compareIds.length) {
      setCompareIds(compareCards.map(card => card.id));
      return;
    }
    if (ownedCardId && !cards.some(card => card.id === ownedCardId)) {
      setOwnedCardId("");
      return;
    }
    try {
      localStorage.setItem("ciq_compare_cards", JSON.stringify(compareIds));
      if (ownedCardId) localStorage.setItem("ciq_owned_card", ownedCardId);
      else localStorage.removeItem("ciq_owned_card");
    } catch { /* Browsing and comparisons still work with storage disabled. */ }
  }, [cards, compareCards, compareIds, ownedCardId]);

  const toggleCompare = (cardIdToToggle) => {
    setCompareIds((current) => current.includes(cardIdToToggle)
      ? current.filter((id) => id !== cardIdToToggle)
      : current.length < 3 ? [...current, cardIdToToggle] : current);
  };

  const apply = (card) => {
    if (!card?.applyUrl || card.active === false || card.applicationsOpen === false || card.applicationsOpen === null) return;
    trackApplyClick(card.id, null).catch(() => {});
    recordProductEvent("apply_clicked");
    window.open(card.applyUrl, "_blank", "noopener,noreferrer");
  };

  const markOwned = id => {
    setOwnedCardId(ownedCardId === id ? "" : id);
    if (id !== ownedCardId && !compareIds.includes(id) && compareIds.length < 3) toggleCompare(id);
  };

  return (
    <div className={comparisonMode || !compareCards.length ? "ciq-shell min-h-screen pb-8" : "ciq-shell min-h-screen pb-40"}>
      <header className="ciq-container ciq-container--wide flex flex-wrap items-center justify-between gap-2 py-4">
        <Logo size="md" onClick={() => navigate("/")} />
        <Link to="/" className="ciq-press inline-flex items-center gap-1.5 rounded-full border bg-white px-3 py-2 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}><ArrowLeft className="h-4 w-4" /> Home</Link>
      </header>
      <CustomerNav />

      <main className="ciq-container ciq-container--wide">
        {comparisonMode ? <ComparisonWorkspace resultsFirst={initialFilters.view === "results"} cards={cards} selected={compareCards} loading={loading} error={error} onRetry={retryCatalogue} ownedCardId={ownedCardId} onToggle={toggleCompare} onOwned={setOwnedCardId} /> : <>
        <section className="pt-4 text-center">
          <div className="text-xs font-bold uppercase tracking-wider" style={{ color: "var(--ciq-teal)" }}>Explore without the quiz</div>
          <h1 className="mt-2 font-display text-3xl font-extrabold" style={{ color: "var(--ciq-ink)" }}>Find any credit card</h1>
          <p className="mx-auto mt-2 max-w-xl text-sm leading-relaxed text-[var(--ciq-ink-soft)]">Search by name, bank or benefit. Pick up to three cards to compare fees and rewards.</p>
        </section>

        <section aria-label="Card filters" className="top-0 z-20 -mx-2 [@media(min-height:560px)]:sticky mt-4 grid grid-cols-2 gap-2 rounded-2xl bg-[var(--ciq-bg)] p-2 lg:grid-cols-[2fr_1fr_1fr]">
          <div className="col-span-2 flex min-h-12 items-center gap-2 rounded-xl border bg-white pl-3 pr-1 focus-within:ring-2 focus-within:ring-[var(--ciq-teal)] lg:col-span-1">
            <Search aria-hidden="true" className="h-5 w-5 shrink-0 text-[var(--ciq-ink-soft)]" />
            <input ref={searchField} value={query} onChange={event => setQuery(event.target.value)}
              placeholder="Search cards and benefits" className="min-w-0 flex-1 bg-transparent text-base outline-none" aria-label="Search cards" />
            {query && <button type="button" className="grid h-11 w-11 shrink-0 place-items-center rounded-xl" onClick={() => { setQuery(""); searchField.current?.focus(); }} aria-label="Clear search"><X className="h-4 w-4" /></button>}
          </div>
          <select value={issuer} onChange={event => setIssuer(event.target.value)} disabled={loading || error}
            className="min-h-11 w-full min-w-0 truncate rounded-xl border bg-white px-2 text-base lg:px-3" aria-label="Filter by issuer">
            <option value="all">All issuers</option>
            {issuers.map(name => <option key={name} value={name}>{name}</option>)}
          </select>
          <select value={category} onChange={event => setCategory(event.target.value)} disabled={loading || error}
            className="min-h-11 w-full min-w-0 truncate rounded-xl border bg-white px-2 text-base lg:px-3" aria-label="Filter by category">
            <option value="all">All categories</option>
            {availableCategories.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
          </select>
        </section>

        {loading && <div className="flex min-h-48 items-center justify-center gap-3 text-sm" role="status"><Loader2 aria-hidden="true" className="h-6 w-6 ciq-spin text-[var(--ciq-teal)]" />Loading cards…</div>}
        {error && <div role="alert" className="mt-6 rounded-2xl border bg-white p-5 text-center text-sm">
          We couldn’t load the catalogue. <button type="button" className="min-h-11 px-2 font-bold text-[var(--ciq-teal)] underline" onClick={retryCatalogue}>Try again</button>
        </div>}
        {!loading && !error && <>
          <div role="group" aria-label="Browse by category" className="mt-2 flex gap-2 overflow-x-auto p-1 lg:flex-wrap">
            <span className="sr-only">Browse by category</span>
            {[["all", "All cards"], ...POPULAR_CATEGORIES].map(([value, label]) =>
              <button type="button" key={value} onClick={() => setCategory(value)} aria-pressed={category === value}
                className="min-h-10 shrink-0 rounded-full border px-3 text-sm font-semibold focus-visible:outline-offset-2"
                style={{ borderColor: category === value ? "var(--ciq-teal-600)" : "var(--ciq-line)", background: category === value ? "var(--ciq-teal-600)" : "#fff", color: category === value ? "#fff" : "var(--ciq-ink)" }}>
                {label}
              </button>)}
          </div>
          <div className="mt-2 flex min-h-11 flex-wrap items-center justify-between gap-2 text-sm">
            <span role="status" aria-atomic="true">{filtered.length} card{filtered.length === 1 ? "" : "s"} found</span>
            {filtersActive && <button type="button" onClick={resetFilters} className="min-h-11 px-2 font-semibold text-[var(--ciq-teal)] underline">Reset filters</button>}
          </div>
          <div className="mt-1 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {filtered.slice(0, visible).map((card) => {
              const comparing = compareIds.includes(card.id);
              const compareFull = compareIds.length >= 3 && !comparing;
              return <article key={card.id} className="flex min-w-0 flex-col rounded-2xl border bg-white p-4 text-left [overflow-wrap:anywhere]" style={{ borderColor: comparing ? "var(--ciq-teal-600)" : "var(--ciq-line)" }}>
              <Link to={`/cards/${encodeURIComponent(card.id)}/`} aria-label={`View ${card.name} details`} className="ciq-press flex flex-1 flex-col rounded-lg">
                <div className="flex items-start gap-3">
                  <div className="w-20 flex-shrink-0"><CreditCardVisual card={card} size="thumbnail" /></div>
                  <div className="min-w-0 flex-1"><h2 className="font-display text-base font-extrabold" style={{ color: "var(--ciq-ink)" }}>{card.name}</h2><div className="mt-0.5 text-xs" style={{ color: "var(--ciq-ink-soft)" }}>{card.issuer}</div></div>
                </div>
                <p className="mt-3 text-sm font-semibold leading-relaxed" style={{ color: "var(--ciq-ink)" }}>{card.rewardLine}</p>
                {card.editorial?.summary && <p className="mt-2 line-clamp-3 text-sm leading-relaxed" style={{ color: "var(--ciq-ink-soft)" }}><span className="font-bold" style={{ color: "var(--ciq-teal)" }}>FindMyBest.cards take: </span>{card.editorial.summary}</p>}
                <div className="mt-3 flex items-center justify-between gap-3 border-t pt-3 text-sm" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink-soft)" }}><span><span className="block text-xs font-semibold">Annual fee</span>{card.annualFee || "Fee not specified"}</span><span className="flex-shrink-0 font-bold" style={{ color: "var(--ciq-teal)" }}>Full details</span></div>
              </Link>
              <div className="mt-4 grid grid-cols-2 gap-2">
                <button type="button" aria-pressed={ownedCardId === card.id} aria-label={`I have this card, ${card.name}`}
                  onClick={() => markOwned(card.id)}
                  className="flex min-h-11 items-center justify-center gap-1 rounded-xl border px-1 text-xs font-semibold aria-pressed:border-[var(--ciq-teal)] aria-pressed:bg-violet-50 aria-pressed:text-[var(--ciq-teal)]">
                  {ownedCardId === card.id ? <><Check className="h-4 w-4 shrink-0" /> This is my card</> : "I have this card"}
                </button>
                <button type="button" disabled={compareFull} aria-pressed={comparing}
                  aria-label={`${comparing ? "Remove from comparison" : "Add to compare"}, ${card.name}`}
                  onClick={() => toggleCompare(card.id)}
                  className="flex min-h-11 items-center justify-center gap-1 rounded-xl border border-[var(--ciq-teal)] px-1 text-xs font-semibold text-[var(--ciq-teal)] aria-pressed:bg-violet-50 disabled:border-[var(--ciq-line)] disabled:text-[var(--ciq-ink-soft)]">
                  {comparing ? <><Check className="h-4 w-4 shrink-0" /> Added to compare</> : <><GitCompare className="h-4 w-4 shrink-0" /> {compareFull ? "Compare tray full" : "Add to compare"}</>}
                </button>
              </div>
              </article>;
            })}
          </div>
          {filtered.length === 0 && <div className="mt-8 rounded-2xl border bg-white p-6 text-center"><div className="font-display font-bold">No matching cards</div><p className="mt-1 text-sm" style={{ color: "var(--ciq-ink-soft)" }}>Try fewer words or reset the filters to see all cards.</p></div>}
          {visible < filtered.length && <button type="button" onClick={() => setVisible((count) => count + PAGE_SIZE)} className="ciq-press mt-5 w-full rounded-2xl border bg-white py-3 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}>Show more cards</button>}
        </>}
        </>}
      </main>

      {cardId && (
        <dialog ref={detailDialog} aria-label="Card details" onCancel={() => navigate("/cards")}
          className="fixed inset-x-0 bottom-0 top-auto m-0 mx-auto max-h-[94dvh] w-full max-w-3xl overflow-y-auto overscroll-contain rounded-t-3xl bg-white p-0 text-[var(--ciq-ink)] backdrop:bg-black/40 sm:inset-y-0 sm:my-auto sm:rounded-3xl">
          <div className="sticky top-0 z-10 flex items-start justify-between gap-2 border-b bg-white p-4 sm:px-6">
            <div>
              <h2 className="font-display text-xl font-extrabold">{detailLoading ? "Loading card…" : selected?.name || (detailError ? "Card details unavailable" : "Card not found")}</h2>
              {selected && <div className="mt-0.5 text-sm text-[var(--ciq-ink-soft)]">{selected.issuer}</div>}
            </div>
            <Link to="/cards" className="grid h-11 w-11 shrink-0 place-items-center rounded-full border" aria-label="Close card details"><X className="h-4 w-4" /></Link>
          </div>
          <div className="p-5 sm:p-6">
            {detailLoading ? <div className="grid min-h-48 place-items-center" role="status"><Loader2 className="h-7 w-7 ciq-spin text-[var(--ciq-teal)]" /><span className="sr-only">Loading card details</span></div>
              : selected ? <CardDetails card={selected} heading="Everything we know about this card" onApply={() => apply(selected)} />
              : detailError ? <div role="alert" className="text-sm">We couldn’t load this card. <button type="button" className="min-h-11 px-2 font-semibold underline" onClick={() => setDetailRetry(value => value + 1)}>Try again</button></div>
              : <p>This card is not in the current public catalogue.</p>}
          </div>
        </dialog>
      )}
      {!comparisonMode && compareCards.length > 0 && (
        <aside aria-label="Comparison tray" className="fixed inset-x-0 bottom-0 z-40 border-t bg-white pb-[env(safe-area-inset-bottom)] shadow-lg">
          <div className="ciq-container ciq-container--wide py-2">
            <div className="flex items-center gap-2">
              <div className="min-w-0 flex-1 text-xs font-bold sm:text-sm" role="status">
                {compareCards.some(card => card.id === ownedCardId) ? "Compare with your card" : `Compare ${compareCards.length} of 3 cards`}
                {compareCards.length === 1 && <span className="block font-normal text-[var(--ciq-ink-soft)]">Add one more</span>}
              </div>
              <button type="button" onClick={() => setCompareIds([])} className="min-h-11 px-1 text-sm font-semibold underline">Clear</button>
              {compareCards.length > 1 && <CardShare selected={compareCards} compact />}
              <button type="button" disabled={compareCards.length < 2} onClick={() => navigate("/cards?mode=compare&view=results")}
                className="min-h-11 rounded-xl bg-[var(--ciq-teal-600)] px-4 text-sm font-semibold text-white disabled:bg-[var(--ciq-ink-soft)]">
                Compare
              </button>
            </div>
            <div className="mt-1 flex gap-2 overflow-x-auto p-1">
              {compareCards.map(card => <button type="button" key={card.id} onClick={() => toggleCompare(card.id)}
                aria-label={`Remove ${card.name} from comparison`}
                className="flex min-h-10 shrink-0 items-center gap-2 rounded-xl bg-violet-50 px-3 text-sm font-medium text-[var(--ciq-teal)]">
                {card.id === ownedCardId ? "Your card: " : ""}{card.name}<X className="h-4 w-4 shrink-0" />
              </button>)}
            </div>
          </div>
        </aside>
      )}
    </div>
  );
}

export { matchesCategory };

function hashFilters() {
  try {
    const query = window.location.hash.split("?")[1] || "";
    return Object.fromEntries(new URLSearchParams(query));
  } catch (error) { return {}; }
}
