import React, { useEffect, useState } from "react";
import Logo from "./Logo";
import NavigationSearch from "./NavigationSearch";

// Place search beside the wordmark in legacy header wrappers.
export default function HeaderBrand(props) {
  const [menuOpen, setMenuOpen] = useState(false);
  useEffect(() => {
    const update = event => setMenuOpen(Boolean(event.detail));
    document.addEventListener("header-menu-state", update);
    return () => document.removeEventListener("header-menu-state", update);
  }, []);
  return <><Logo {...props} /><NavigationSearch />
    <button type="button" className="header-menu-toggle" aria-label="Main menu" aria-expanded={menuOpen}
      aria-controls="site-main-navigation" onClick={() => document.dispatchEvent(new Event("header-menu-toggle"))}>
      <svg className="icon-menu" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><path d="M4 9h16M4 15h16" /></svg>
      <svg className="icon-close" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round"><path d="M6 6l12 12M18 6 6 18" /></svg>
    </button>
  </>;
}
