import React, { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import NAV_MENUS from "../data/navigationMenus.json";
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
  "/alerts/": "/alerts",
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
  if (pathname === "/quiz") return "/quiz/";
  if (["/calculator", "/reward-calculator", "/mcc-checker", "/wallet-picker", "/lounge-checker"].includes(pathname)) {
    return "/calculator/";
  }
  if (pathname === "/updates" || pathname === "/restricted-cards") return "/guides/";
  return null;
}

function isMobileViewport() {
  return typeof window !== "undefined" && Boolean(window.matchMedia?.("(max-width: 919px)").matches);
}

export default function CustomerNav({ onHome } = {}) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [mobileView, setMobileView] = useState(null);
  const [openCurtain, setOpenCurtain] = useState(null);
  const [, setRouteTick] = useState(0);
  const nav = useRef(null);
  const openTimer = useRef(null);
  const closeTimer = useRef(null);
  const hoverOpenedAt = useRef(0);

  const clearTimers = () => {
    clearTimeout(openTimer.current);
    clearTimeout(closeTimer.current);
    openTimer.current = null;
    closeTimer.current = null;
  };

  useEffect(() => {
    const syncRoute = () => setRouteTick((tick) => tick + 1);
    const closeAll = () => {
      clearTimers();
      setMobileOpen(false);
      setMobileView(null);
      setOpenCurtain(null);
    };
    const closeCurtainOnly = () => {
      clearTimers();
      setOpenCurtain(null);
    };
    const toggleMenu = () => {
      clearTimers();
      setOpenCurtain(null);
      setMobileOpen((value) => {
        if (value) setMobileView(null);
        return !value;
      });
    };
    const outside = (event) => {
      if (!nav.current) return;
      const inNav = event.composedPath().includes(nav.current);
      const inToggle = event.target instanceof Element && event.target.closest(".header-menu-toggle");
      if (!inNav && !inToggle) setOpenCurtain(null);
    };
    const onResize = () => {
      if (!isMobileViewport()) {
        setMobileOpen(false);
        setMobileView(null);
      }
    };
    const onDocKeyDown = (event) => {
      if (event.key !== "Escape") return;
      if (nav.current?.classList.contains("is-mobile-open")) {
        event.preventDefault();
        closeAll();
        document.querySelector(".header-menu-toggle")?.focus();
      } else {
        setOpenCurtain((cur) => {
          if (!cur) return cur;
          event.preventDefault();
          const trigger = nav.current?.querySelector(`[data-curtain-trigger="${cur}"]`);
          if (nav.current?.contains(document.activeElement)) trigger?.focus();
          return null;
        });
      }
    };
    window.addEventListener("hashchange", syncRoute);
    window.addEventListener("popstate", syncRoute);
    window.addEventListener("resize", onResize);
    document.addEventListener("keydown", onDocKeyDown);
    document.addEventListener("header-search-open", closeAll);
    document.addEventListener("header-menu-toggle", toggleMenu);
    document.addEventListener("nav-backdrop-click", closeCurtainOnly);
    document.addEventListener("click", outside);
    return () => {
      clearTimers();
      window.removeEventListener("hashchange", syncRoute);
      window.removeEventListener("popstate", syncRoute);
      window.removeEventListener("resize", onResize);
      document.removeEventListener("keydown", onDocKeyDown);
      document.removeEventListener("header-search-open", closeAll);
      document.removeEventListener("header-menu-toggle", toggleMenu);
      document.removeEventListener("nav-backdrop-click", closeCurtainOnly);
      document.removeEventListener("click", outside);
    };
  }, []);

  useEffect(() => {
    document.body.classList.toggle("nav-scroll-lock", mobileOpen);
    document.dispatchEvent(new CustomEvent("header-menu-state", { detail: mobileOpen }));
    return () => document.body.classList.remove("nav-scroll-lock");
  }, [mobileOpen]);

  useEffect(() => {
    document.dispatchEvent(new CustomEvent("header-curtain-state", { detail: openCurtain }));
    if (openCurtain) document.dispatchEvent(new Event("header-curtain-open"));
  }, [openCurtain]);

  const active = activeDestination();
  const base = process.env.PUBLIC_URL || "";

  const closeAll = () => {
    clearTimers();
    setMobileOpen(false);
    setMobileView(null);
    setOpenCurtain(null);
  };

  const renderAnchor = ({ label, href, muted }, extraClass = "") => {
    const className = [extraClass, muted ? "is-muted" : ""].filter(Boolean).join(" ") || undefined;
    const props = {
      className,
      onClick: (event) => {
        closeAll();
        if (href === "/" && onHome) { event.preventDefault(); onHome(); }
      },
    };
    if (process.env.NODE_ENV === "development" && routes[href]) {
      return <Link key={href + label} to={routes[href]} {...props}>{label}</Link>;
    }
    return <a key={href + label} href={base + href} {...props}>{label}</a>;
  };

  const renderCurtain = (key) => {
    const columns = NAV_MENUS.curtains[key] || [];
    const isVisible = mobileOpen ? mobileView === key : openCurtain === key;
    return (
      <div
        className="nav-curtain"
        id={`nav-curtain-${key}`}
        data-curtain-panel={key}
        hidden={!isVisible}
      >
        <div className="nav-curtain-inner">
          {columns.map((col) => (
            <div key={col.heading} className={`nav-curtain-col nav-curtain-col--${col.tier || "secondary"}`}>
              <p className="nav-curtain-heading">{col.heading}</p>
              <ul>
                {col.links.map((link) => (
                  <li key={link.href + link.label}>{renderAnchor(link)}</li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    );
  };

  return (
    <nav
      ref={nav}
      id="site-main-navigation"
      data-menu-ready="true"
      data-mobile-view={mobileView || undefined}
      className={`main-navigation${mobileOpen ? " is-mobile-open" : ""}`}
      aria-label="Main navigation"
    >
      <div className="nav-mobile-header">
        <button
          type="button"
          className="nav-mobile-back"
          hidden={!mobileView}
          aria-label="Back to main menu"
          onClick={() => setMobileView(null)}
        >
          ‹ Back
        </button>
        <button
          type="button"
          className="nav-mobile-close"
          aria-label="Close menu"
          onClick={() => { closeAll(); document.querySelector(".header-menu-toggle")?.focus(); }}
        >
          ×
        </button>
      </div>
      <div className="main-navigation-links">
        {NAV_MENUS.topItems.map((item) => {
          const isCurrent = active === item.href;
          if (item.curtain) {
            const key = item.curtain;
            const expanded = mobileOpen ? mobileView === key : openCurtain === key;
            return (
              <div
                key={key}
                className="nav-item"
                data-nav-group={key}
                onMouseEnter={() => {
                  if (isMobileViewport() || mobileOpen) return;
                  clearTimeout(closeTimer.current);
                  openTimer.current = setTimeout(() => {
                    hoverOpenedAt.current = Date.now();
                    setOpenCurtain(key);
                  }, 70);
                }}
                onMouseLeave={() => {
                  if (isMobileViewport() || mobileOpen) return;
                  clearTimeout(openTimer.current);
                  closeTimer.current = setTimeout(() => setOpenCurtain(null), 140);
                }}
              >
                <a
                  href={base + item.href}
                  className={`nav-top-link${openCurtain === key ? " is-open" : ""}`}
                  data-curtain-trigger={key}
                  aria-expanded={expanded}
                  aria-controls={`nav-curtain-${key}`}
                  aria-current={isCurrent ? "page" : undefined}
                  onClick={(event) => {
                    event.preventDefault();
                    if (mobileOpen) {
                      setMobileView(key);
                      if (nav.current) nav.current.scrollTop = 0;
                      return;
                    }
                    setOpenCurtain((cur) => {
                      if (cur === key) {
                        if (hoverOpenedAt.current && Date.now() - hoverOpenedAt.current < 450) {
                          hoverOpenedAt.current = 0;
                          return cur;
                        }
                        return null;
                      }
                      hoverOpenedAt.current = 0;
                      return key;
                    });
                  }}
                >
                  {item.label}
                  <span className="nav-chevron" aria-hidden="true">›</span>
                </a>
                {renderCurtain(key)}
              </div>
            );
          }
          const isDevRoute = process.env.NODE_ENV === "development" && routes[item.href];
          const commonProps = {
            className: "nav-top-link",
            "aria-current": isCurrent ? "page" : undefined,
            onClick: closeAll,
          };
          return isDevRoute
            ? <Link key={item.href} to={routes[item.href]} {...commonProps}>{item.label}</Link>
            : <a key={item.href} href={base + item.href} {...commonProps}>{item.label}</a>;
        })}
        <a
          href={base + NAV_MENUS.cta.href}
          className="nav-top-link nav-mobile-only-cta"
          aria-current={active === NAV_MENUS.cta.href ? "page" : undefined}
          onClick={closeAll}
        >
          {NAV_MENUS.cta.label}
        </a>
      </div>
    </nav>
  );
}
