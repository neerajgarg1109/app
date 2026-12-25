import React, { useEffect, useState } from "react";
import Logo from "./Logo";
import NavigationSearch from "./NavigationSearch";

// Place search beside the wordmark in each page's existing header.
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
      <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M3 6h18M3 12h18M3 18h18" /></svg>
    </button>
  </>;
}
