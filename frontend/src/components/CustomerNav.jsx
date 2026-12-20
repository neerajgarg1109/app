import React from "react";
import { Link } from "react-router-dom";

import NAV_ITEMS from "../data/mainNavigation.json";

export default function CustomerNav({ onHome } = {}) {
  const location = currentHashLocation();
  return (
    <nav className="ciq-container ciq-container--wide" aria-label="Main navigation">
      <div className="flex gap-2 overflow-x-auto pb-2 sm:flex-wrap sm:overflow-visible">
        {NAV_ITEMS.map((item) => {
          const current = location.pathname;
          const active = item.href === "/reward-calculator/"
            ? current === "/reward-calculator"
            : item.href === "/mcc-checker/"
              ? current === "/mcc-checker"
            : item.href === "/wallet-picker/"
              ? current === "/wallet-picker"
            : item.href === "/lounge-checker/"
              ? current === "/lounge-checker"
            : item.href === "/" ? current === "/" : item.href === "/catalog/" ? current.startsWith("/cards") : item.href === "/calculator/" ? current.startsWith("/calculator") : false;
          const localRoute = process.env.NODE_ENV === "development" ? localRouteFor(item.href) : null;
          const className = "ciq-press shrink-0 rounded-full border bg-white px-3 py-2.5 text-center text-xs font-semibold sm:py-2 sm:text-sm";
          const style = {
            borderColor: active ? "var(--ciq-teal-600)" : "var(--ciq-line)",
            background: active ? "#f2faf7" : "#fff",
            color: active ? "var(--ciq-teal)" : "var(--ciq-ink)",
          };
          if (localRoute) return <Link key={item.label} to={localRoute} onClick={item.href === "/" ? onHome : undefined} aria-current={active ? "page" : undefined} className={className} style={style}>{item.label}</Link>;
          if (item.href) return <a key={item.label} href={`${process.env.PUBLIC_URL}${item.href}`} onClick={item.href === "/" && onHome ? (event) => { event.preventDefault(); onHome(); } : undefined} aria-current={active ? "page" : undefined} className={className} style={style}>{item.label}</a>;
          return <Link key={item.label} to={item.to} onClick={item.to === "/" ? onHome : undefined} aria-current={active ? "page" : undefined} className={className} style={style}>{item.label}</Link>;
        })}
      </div>
    </nav>
  );
}

function localRouteFor(destination) {
  return ({
    "/": "/",
    "/compare/": "/cards?mode=compare",
    "/catalog/": "/cards",
    "/calculator/": "/calculator",
    "/reward-calculator/": "/reward-calculator",
    "/mcc-checker/": "/mcc-checker",
    "/wallet-picker/": "/wallet-picker",
    "/lounge-checker/": "/lounge-checker",
    "/lounges/": "/cards?category=travel",
    "/guides/": "/updates",
  })[destination] || null;
}

function currentHashLocation() {
  const raw = typeof window === "undefined" ? "/" : (window.location.hash.replace(/^#/, "") || "/");
  const [pathname, query = ""] = raw.split("?");
  return { pathname, search: query ? `?${query}` : "" };
}

function isActive(destination, pathname, search) {
  const [path, query = ""] = destination.split("?");
  if (path === "/cards" && pathname.startsWith("/cards/")) return !query;
  if (pathname !== path) return false;
  const comparing = new URLSearchParams(search).get("mode") === "compare" || new URLSearchParams(search).has("compare");
  return path === "/cards" ? Boolean(query) === comparing : query ? search === `?${query}` : true;
}
