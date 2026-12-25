import React, { useRef, useState } from "react";
import { Link } from "react-router-dom";
import NAV_ITEMS from "../data/mainNavigation.json";
import useNavigationSearch from "./NavigationSearch";
import "./CustomerNav.css";

const routes = {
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
};

function activeDestination() {
  const raw = typeof window === "undefined" ? "/" : window.location.hash.slice(1);
  const [pathname, query] = raw.split("?");
  const params = new URLSearchParams(query);
  if (pathname === "/cards") {
    if (params.get("mode") === "compare" || params.has("compare")) return "/compare/";
    return params.get("category") === "travel" ? "/lounges/" : "/catalog/";
  }
  if (pathname.startsWith("/cards/")) return "/catalog/";
  if (pathname === "/restricted-cards") return "/guides/";
  return Object.keys(routes).find((key) => routes[key] === (pathname || "/"));
}

export default function CustomerNav({ onHome } = {}) {
  const [expanded, setExpanded] = useState(false);
  const toggle = useRef(null);
  const { triggerElement, panelElement, closeSearch } = useNavigationSearch(() => setExpanded(false));
  const active = activeDestination();
  const link = ({ label, href }) => {
    const props = {
      className: href === "/" ? "nav-home-link" : undefined,
      "aria-current": active === href ? "page" : undefined,
      onClick: (event) => {
        setExpanded(false);
        if (href === "/" && onHome) { event.preventDefault(); onHome(); }
      },
    };
    if (process.env.NODE_ENV === "development" && routes[href]) {
      return <Link key={href} to={routes[href]} {...props}>{label}</Link>;
    }
    return <a key={href} href={process.env.PUBLIC_URL + href} {...props}>{label}</a>;
  };

  return (
    <nav className="main-navigation" aria-label="Main navigation" onKeyDown={(event) => {
      if (event.key === "Escape" && expanded) { setExpanded(false); toggle.current.focus(); }
    }}>
      <div className="main-navigation-links">
        {triggerElement}
        {NAV_ITEMS.slice(0, 3).map(link)}
        <button type="button" ref={toggle} className="nav-toggle" aria-label="More tools and guides"
          aria-expanded={expanded} aria-controls="nav-tools" onClick={() => { closeSearch(); setExpanded(!expanded); }}>More</button>
        <div className="nav-more-links" id="nav-tools">{NAV_ITEMS.slice(3).map(link)}</div>
      </div>
      {panelElement}
    </nav>
  );
}
