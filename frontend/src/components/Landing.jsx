import React, { useEffect, useState } from "react";
import Logo from "./HeaderBrand";
import { getResult } from "../api";
import CustomerNav from "./CustomerNav";
import HOME_COPY from "../data/homeCopy.json";
import "./Landing.css";

export default function Landing({ onStart, onResume, resumeStep, savedResult }) {
  const [savedCardName, setSavedCardName] = useState(null);
  const publicUrl = process.env.PUBLIC_URL || "";

  useEffect(() => {
    let active = true;
    setSavedCardName(null);
    if (savedResult?.resultId) {
      getResult(savedResult.resultId)
        .then((result) => { if (active) setSavedCardName(result?.scored?.[0]?.card?.name || null); })
        .catch(() => {});
    }
    return () => { active = false; };
  }, [savedResult?.resultId]);

  return (
    <div className="hm-shell">
      <header className="ciq-container ciq-container--wide py-3 sm:py-5">
        <Logo size="md" />
      </header>
      <CustomerNav />

      <main className="home-minimal">
        <section className="hm-first">
          <h1>{HOME_COPY.headline}</h1>
          <p className="hm-sub">{HOME_COPY.subheadline}</p>

          {(resumeStep || savedResult?.resultId) && (
            <div className="hm-resume">
              {resumeStep && (
                <button type="button" onClick={onResume} className="hm-resume-link">
                  Resume where you left off · Question {resumeStep}
                </button>
              )}
              {savedResult?.resultId && (
                <a href={`${publicUrl}/#/r/${savedResult.resultId}`} className="hm-resume-link">
                  Open saved result{savedCardName ? ` · ${savedCardName}` : ""}
                </a>
              )}
            </div>
          )}

          <div className="hm-cta">
            <button type="button" onClick={onStart} className="hm-pill">
              {resumeStep ? "Start a new questionnaire" : HOME_COPY.primaryCta}
            </button>
            <a href={`${publicUrl}${HOME_COPY.secondaryCtaHref}`}>
              {HOME_COPY.secondaryCta} ›
            </a>
          </div>

          <div className="hm-tools" aria-label={HOME_COPY.toolsHeading}>
            <p className="hm-tools-label">{HOME_COPY.toolsHeading}</p>
            <div className="hm-tools-grid">
              {HOME_COPY.tools.map((item) => (
                <a key={item.href} className="hm-tool" href={`${publicUrl}${item.href}`}>
                  <b>{item.title}</b>
                  <span>{item.text}</span>
                </a>
              ))}
            </div>
          </div>
        </section>

        <section className="hm-soft" aria-labelledby="home-categories-title">
          <h2 id="home-categories-title">{HOME_COPY.categoriesHeading}</h2>
          <div className="hm-grid">
            {HOME_COPY.categories.map((item) => (
              <a key={item.href} className="hm-tile" href={`${publicUrl}${item.href}`}>
                <b>{item.title}</b>
                <span>{item.text}</span>
                <em>{item.cta} ›</em>
              </a>
            ))}
          </div>
          <div className="hm-cta">
            <a href={`${publicUrl}${HOME_COPY.categoriesMoreHref}`}>
              {HOME_COPY.categoriesMoreLabel} ›
            </a>
          </div>
        </section>

        <section aria-labelledby="home-comparisons-title">
          <h2 id="home-comparisons-title">{HOME_COPY.comparisonsHeading}</h2>
          <div className="hm-list">
            {HOME_COPY.comparisons.map((item) => (
              <a key={item.href} href={`${publicUrl}${item.href}`}>
                {item.label}
              </a>
            ))}
          </div>
          <div className="hm-cta">
            <a href={`${publicUrl}${HOME_COPY.comparisonsMoreHref}`}>
              {HOME_COPY.comparisonsMoreLabel} ›
            </a>
          </div>
        </section>

        <section className="hm-soft" aria-labelledby="home-methodology-title">
          <h2 id="home-methodology-title">{HOME_COPY.methodologyHeading}</h2>
          <p className="hm-sub">{HOME_COPY.methodologyText}</p>
          <div className="hm-cta">
            {HOME_COPY.methodologyLinks.map((item) => (
              <a key={item.href} href={`${publicUrl}${item.href}`}>
                {item.label} ›
              </a>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
