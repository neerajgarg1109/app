import React, { useEffect, useRef, useState } from "react";
import cardSearch from "../utils/cardNavigationSearch";
import "./CustomerNav.css";

const base = process.env.PUBLIC_URL || "";
const development = process.env.NODE_ENV === "development";

export default function NavigationSearch() {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [cards, setCards] = useState(null);
  const [failed, setFailed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [cardLimit, setCardLimit] = useState(6);
  const [issuerLimit, setIssuerLimit] = useState(4);
  const root = useRef(null);
  const input = useRef(null);
  const mobileToggle = useRef(null);
  const panel = useRef(null);
  const focusResult = useRef(null);

  const showSearch = () => {
    setOpen(true);
    document.dispatchEvent(new Event("header-search-open"));
  };

  useEffect(() => {
    if (!open) return undefined;
    const outside = event => {
      if (!event.composedPath().includes(root.current)) setOpen(false);
    };
    document.addEventListener("click", outside);
    document.addEventListener("focusin", outside);
    return () => {
      document.removeEventListener("click", outside);
      document.removeEventListener("focusin", outside);
    };
  }, [open]);

  useEffect(() => {
    if (!open || cards || failed) return undefined;
    let active = true;
    setLoading(true);
    const file = development ? "/cards-catalog-summary.json" : "/card-search-index.json";
    fetch(base + file).then(response => {
      if (!response.ok) throw new Error("Search unavailable");
      return response.json();
    }).then(data => {
      if (!Array.isArray(data)) throw new Error("Invalid search index");
      if (active) setCards(data);
    }).catch(() => { if (active) setFailed(true); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [open, cards, failed]);

  useEffect(() => {
    if (!focusResult.current) return;
    const { group, index } = focusResult.current;
    panel.current?.querySelector(`[data-search-group="${group}"] li:nth-child(${index + 1}) a`)?.focus();
    focusResult.current = null;
  }, [cardLimit, issuerLimit]);

  const found = cardSearch.searchCatalog(cards || [], query, cardLimit, issuerLimit);
  const expand = group => {
    focusResult.current = { group, index: group === "issuers" ? found.issuers.length : found.cards.length };
    if (group === "issuers") setIssuerLimit(value => value + 4);
    else setCardLimit(value => value + 6);
  };
  const cardUrl = card => development ? base + "/#/cards/" + encodeURIComponent(card.id)
    : base + "/cards/" + encodeURIComponent(card.id) + "/";
  const issuerUrl = issuer => development ? base + "/#/cards?issuer=" + encodeURIComponent(issuer.name)
    : base + "/issuers/" + issuer.slug + "/";
  const status = !query.trim() ? "Enter a card or issuer name."
    : !cards ? (loading ? "Loading card search…" : "Card search is unavailable. Use the browse links below.")
      : found.cardCount || found.issuerCount
        ? `Showing ${found.cards.length} of ${found.cardCount} cards and ${found.issuers.length} of ${found.issuerCount} issuers.`
        : "No matches. Try a shorter card or issuer name.";
  const close = () => {
    if (window.matchMedia?.("(max-width: 700px)").matches) mobileToggle.current?.focus();
    else input.current?.focus();
    setOpen(false);
  };

  return <div className={`header-search${open ? " is-open" : ""}`} ref={root} onKeyDown={event => {
    if (event.key === "Escape" && open) { event.preventDefault(); event.stopPropagation(); close(); }
  }}>
    <button type="button" className="header-search-toggle" ref={mobileToggle} aria-label="Search cards and issuers"
      aria-expanded={open} aria-controls="header-search-field" onClick={() => {
        if (open) setOpen(false);
        else { showSearch(); requestAnimationFrame(() => input.current?.focus()); }
      }}>
      <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="10.5" cy="10.5" r="6.5" /><path d="m16 16 5 5" /></svg>
    </button>
    <form id="header-search-field" className="header-search-field" role="search" onSubmit={event => {
      event.preventDefault(); panel.current?.querySelector(".nav-search-results a")?.focus();
    }}>
      <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="10.5" cy="10.5" r="6.5" /><path d="m16 16 5 5" /></svg>
      <input ref={input} id="nav-card-query" type="search" aria-label="Search cards or issuers" placeholder="Search cards or issuers"
        autoComplete="off" aria-controls="nav-card-search" aria-expanded={open} onFocus={showSearch} value={query}
        onKeyDown={event => {
          if (event.key === "ArrowDown") { event.preventDefault(); panel.current?.querySelector(".nav-search-results a")?.focus(); }
        }} onChange={event => { setQuery(event.target.value); setCardLimit(6); setIssuerLimit(4); }} />
    </form>
    <div ref={panel} className="nav-search-panel" id="nav-card-search" hidden={!open}>
      {open && <><p className="nav-search-status" role="status">{status}</p>
        <div className="nav-search-results">
          {!!found.issuers.length && <section data-search-group="issuers"><h2>Issuers</h2><ul>{found.issuers.map(issuer =>
            <li key={issuer.slug}><a href={issuerUrl(issuer)}>{issuer.name}</a></li>)}</ul>
            {found.issuers.length < found.issuerCount && <button type="button" onClick={() => expand("issuers")}>Show more issuers</button>}</section>}
          {!!found.cards.length && <section data-search-group="cards"><h2>Cards</h2><ul>{found.cards.map(card =>
            <li key={card.id}><a href={cardUrl(card)}>{card.name}<small>{card.issuer}</small></a></li>)}</ul>
            {found.cards.length < found.cardCount && <button type="button" onClick={() => expand("cards")}>Show more cards</button>}</section>}
        </div>
        {failed && <button type="button" onClick={() => setFailed(false)}>Retry search</button>}
        <p className="nav-search-browse"><a href={base + "/catalog/#card-list"}>Browse all cards</a> · <a href={base + "/catalog/#issuers"}>Browse issuers</a></p>
      </>}
    </div>
  </div>;
}
