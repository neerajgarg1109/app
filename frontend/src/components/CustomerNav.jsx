import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import NAV_ITEMS from "../data/mainNavigation.json";
import "./CustomerNav.css";

const routes = {
  "/": "/",
  "/compare/": "/cards?mode=compare",
  "/catalog/": "/cards",
  "/quiz/": "/quiz",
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
  const [pathname, query = ""] = raw.split("?");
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
  const [mobileOpen, setMobileOpen] = useState(false);
  const [, setRouteTick] = useState(0);
  const toggle = useRef(null);
  const nav = useRef(null);
  useEffect(() => {
    const syncRoute = () => setRouteTick((tick) => tick + 1);
    window.addEventListener("hashchange", syncRoute);
    window.addEventListener("popstate", syncRoute);
    const closeMenu = () => { setExpanded(false); setMobileOpen(false); };
    const toggleMenu = () => { setExpanded(false); setMobileOpen(value => !value); };
    const outside = event => {
      if (!event.composedPath().includes(nav.current) && !(event.target instanceof Element && event.target.closest(".header-menu-toggle"))) closeMenu();
    };
    document.addEventListener("header-search-open", closeMenu);
    document.addEventListener("header-menu-toggle", toggleMenu);
    document.addEventListener("click", outside);
    return () => {
      window.removeEventListener("hashchange", syncRoute);
      window.removeEventListener("popstate", syncRoute);
      document.removeEventListener("header-search-open", closeMenu);
      document.removeEventListener("header-menu-toggle", toggleMenu);
      document.removeEventListener("click", outside);
    };
  }, []);
  useEffect(() => {
    document.dispatchEvent(new CustomEvent("header-menu-state", { detail: mobileOpen }));
  }, [mobileOpen]);
  const active = activeDestination();
  const link = ({ label, href }) => {
    const props = {
      className: href === "/" ? "nav-home-link" : undefined,
      "aria-current": active === href ? "page" : undefined,
      onClick: (event) => {
        setExpanded(false); setMobileOpen(false);
        if (href === "/" && onHome) { event.preventDefault(); onHome(); }
      },
    };
    if (process.env.NODE_ENV === "development" && routes[href]) {
      return <Link key={href} to={routes[href]} {...props}>{label}</Link>;
    }
    return <a key={href} href={process.env.PUBLIC_URL + href} {...props}>{label}</a>;
  };

  return (
    <nav ref={nav} id="site-main-navigation" data-menu-ready className={`main-navigation${mobileOpen ? " is-mobile-open" : ""}`} aria-label="Main navigation" onKeyDown={(event) => {
      if (event.key === "Escape" && expanded) { setExpanded(false); toggle.current.focus(); }
      if (event.key === "Escape" && mobileOpen) {
        setMobileOpen(false); document.querySelector(".header-menu-toggle")?.focus();
      }
    }}>
      <div className="main-navigation-links">
        {NAV_ITEMS.slice(0, 6).map(link)}
        <button type="button" ref={toggle} className="nav-toggle" aria-label="More tools and guides"
          aria-expanded={expanded} aria-controls="nav-tools" onClick={() => setExpanded(!expanded)}>More</button>
        <div className="nav-more-links" id="nav-tools">{NAV_ITEMS.slice(6).map(link)}</div>
      </div>
    </nav>
  );
}
