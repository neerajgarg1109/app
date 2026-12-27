import React, { useEffect, useId, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import CONTENT from "../data/footerContent.json";
import "./CustomerFooter.css";
import { getSiteContent } from "../api";


export default function CustomerFooter() {
  const { pathname, search } = useLocation();
  const markGradId = `fmb-ftr-${useId().replace(/:/g, "")}`;
  const [groups, setGroups] = useState(CONTENT.groups);
  useEffect(() => {
    if (pathname.startsWith("/admin") || new URLSearchParams(search).get("embedded") === "1") return undefined;
    let active = true;
    getSiteContent().then((data) => {
      if (!active || !Array.isArray(data?.footer_groups)) return;
      setGroups(data.footer_groups);
    }).catch(() => {});
    return () => { active = false; };
  }, [pathname, search]);
  if (pathname.startsWith("/admin") || new URLSearchParams(search).get("embedded") === "1") return null;

  return (
    <>
    <section className="editorial-transparency" aria-label="Editorial and financial transparency"><h2>{CONTENT.transparency.heading}</h2><p>{CONTENT.transparency.body}</p></section>
    <footer className="customer-footer" aria-label="Site footer">
      <div className="customer-footer-inner">
        <div className="customer-footer-grid">
          <div className="customer-footer-about">
            <a href={publicDestination("/")} className="customer-footer-brand" aria-label="FindMyBest.cards home"><span className="customer-footer-mark" aria-hidden="true"><svg viewBox="0 0 64 64" width="32" height="32"><defs><linearGradient id={markGradId} x1="0" y1="0" x2="1" y2="1"><stop stopColor="#0a74f0" /><stop offset="1" stopColor="#064fa8" /></linearGradient></defs><rect width="64" height="64" rx="18" fill={`url(#${markGradId})`} /><rect x="15" y="16" width="32" height="22" rx="5" fill="#fff" fillOpacity="0.34" transform="rotate(-7 31 27)" /><rect x="15" y="24" width="34" height="24" rx="5.5" fill="#fff" /><rect x="21" y="30" width="9" height="6.5" rx="2" fill="#0862d0" /><rect x="21" y="40" width="16" height="2.6" rx="1.3" fill="#0862d0" fillOpacity="0.28" /></svg></span><span>FindMyBest<span className="customer-footer-iq">.cards</span></span></a>
            <p>{CONTENT.description}</p>
          </div>
          {groups.map((group, index) => (
            <section key={group.title} aria-labelledby={`footer-group-${index}`}>
              <h2 id={`footer-group-${index}`}>{group.title}</h2>
              <ul>{group.links.map(({ label, url: storedUrl }) => <li key={`${label}-${storedUrl}`}>
                {localSpaRoute(footerRoute(storedUrl)) ? <Link to={localSpaRoute(footerRoute(storedUrl))}>{label}</Link> : <a href={publicDestination(footerRoute(storedUrl))}>{label}</a>}
              </li>)}</ul>
            </section>
          ))}
        </div>
        <div className="customer-footer-notice">© {new Date().getFullYear()} FindMyBest.cards. {CONTENT.notice}</div>
        <div className="footer-contact-note"><p>Found an outdated fee or reward cap? For editorial feedback, corrections, or affiliate network correspondence, reach out to our editorial team at <a href="mailto:hi@findmybest.cards">hi@findmybest.cards</a>.</p></div>
      </div>
    </footer>
    </>
  );
}

function localSpaRoute(url) {
  if (process.env.NODE_ENV !== "development") return null;
  if (url === "/compare/") return "/cards?mode=compare";
  if (url === "/catalog/") return "/cards";
  if (url === "/quiz/") return "/quiz";
  if (url === "/calculator/") return "/calculator";
  if (url === "/reward-calculator/") return "/reward-calculator";
  if (url === "/mcc-checker/") return "/mcc-checker";
  if (url === "/wallet-picker/") return "/wallet-picker";
  if (url === "/lounge-checker/") return "/lounge-checker";
  if (url === "/alerts/") return "/alerts";
  if (url === "/help/issuers/") return "/help/issuers";
  if (url === "/lounges/") return "/cards?category=travel";
  if (url === "/guides/" || url.startsWith("/guides/new-credit-cards/")) return "/updates";
  if (url.startsWith("/guides/invite-only-credit-cards/")) return "/restricted-cards";
  if (url.startsWith("/guides/how-to-close-a-credit-card/")) return "/help/issuers";
  return null;
}

function publicDestination(url) {
  if (/^https:\/\//.test(url)) return url;
  const publicUrl = process.env.PUBLIC_URL || "";
  if (publicUrl && (url === publicUrl || url.startsWith(`${publicUrl}/`))) return url;
  return `${publicUrl}${url}`;
}

function footerRoute(url) {
  return ({"/": "/", "/quiz": "/quiz/", "/quiz/": "/quiz/", "/cards": "/catalog/", "/cards?mode=compare": "/compare/", "/calculator": "/calculator/", "/reward-calculator": "/reward-calculator/", "/mcc-checker": "/mcc-checker/", "/wallet-picker": "/wallet-picker/", "/wallet-optimizer": "/wallet-picker/", "/lounge-checker": "/lounge-checker/", "/alerts": "/alerts/", "/help/issuers": "/help/issuers/", "/updates": "/guides/new-credit-cards/", "/restricted-cards": "/guides/invite-only-credit-cards/"})[url] || url;
}
