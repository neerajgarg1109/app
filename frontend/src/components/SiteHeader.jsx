import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Logo from "./Logo";
import NavigationSearch from "./NavigationSearch";
import CustomerNav from "./CustomerNav";
import NAV_MENUS from "../data/navigationMenus.json";
import "./CustomerNav.css";

const base = process.env.PUBLIC_URL || "";

export default function SiteHeader({ onHome, subbar = null, className = "" } = {}) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [curtainOpen, setCurtainOpen] = useState(null);

  useEffect(() => {
    const onMenu = (event) => setMenuOpen(Boolean(event.detail));
    const onSearch = (event) => setSearchOpen(Boolean(event.detail));
    const onCurtain = (event) => setCurtainOpen(event.detail || null);
    document.addEventListener("header-menu-state", onMenu);
    document.addEventListener("header-search-state", onSearch);
    document.addEventListener("header-curtain-state", onCurtain);
    return () => {
      document.removeEventListener("header-menu-state", onMenu);
      document.removeEventListener("header-search-state", onSearch);
      document.removeEventListener("header-curtain-state", onCurtain);
    };
  }, []);

  const anyCurtain = Boolean(searchOpen || curtainOpen);
  const isQuiz = typeof window !== "undefined" && window.location.hash.startsWith("#/quiz");
  const ctaContent = NAV_MENUS.cta.label;
  const cta = process.env.NODE_ENV === "development"
    ? <Link to="/quiz" className="nav-quiz-cta" aria-current={isQuiz ? "page" : undefined}>{ctaContent}</Link>
    : <a href={base + NAV_MENUS.cta.href} className="nav-quiz-cta" aria-current={isQuiz ? "page" : undefined}>{ctaContent}</a>;

  return (
    <>
      <div className={`site-topbar${anyCurtain ? " has-open-curtain" : ""}${className ? ` ${className}` : ""}`}>
        <header className="public-site-header ciq-container--wide">
          <Logo size="md" onClick={onHome} />
          <NavigationSearch />
          {cta}
          <button
            type="button"
            className="header-menu-toggle"
            aria-label="Main menu"
            aria-expanded={menuOpen}
            aria-controls="site-main-navigation"
            onClick={() => document.dispatchEvent(new Event("header-menu-toggle"))}
          >
            <svg className="icon-menu" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><path d="M4 9h16M4 15h16" /></svg>
            <svg className="icon-close" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><path d="M6 6l12 12M18 6 6 18" /></svg>
          </button>
          <CustomerNav onHome={onHome} />
        </header>
        {subbar && <div className="site-topbar-subbar">{subbar}</div>}
      </div>
      <div
        className="nav-backdrop"
        data-nav-backdrop
        hidden={!anyCurtain}
        onClick={() => document.dispatchEvent(new Event("nav-backdrop-click"))}
      />
    </>
  );
}
