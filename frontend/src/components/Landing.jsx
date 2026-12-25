import React, { useEffect, useState } from "react";
import { ArrowRight, ShieldCheck, Timer, BellOff, PhoneCall, Sparkles, Search, GitCompare, Newspaper, Building2, Calculator, LockKeyhole, BookOpen, ArrowLeftRight, Wallet, QrCode } from "lucide-react";
import Logo from "./HeaderBrand";
import { TRUST_POINTS } from "../mock/mock";
import { getCards, getCardUpdates, getResult, getSiteContent } from "../api";
import CustomerNav from "./CustomerNav";
import FeaturedCards from "./FeaturedCards";
import HOME_COPY from "../data/homeCopy.json";
import CATALOG_STATS from "../data/catalogStats.json";
import CARD_NEWS from "../data/cardNews.json";
import TOP_COMPARISON_LINKS from "../data/topComparisonLinks.json";

const ICONS = { ShieldCheck, Timer, BellOff };

const PRIMARY_INTENTS = [
  { title: HOME_COPY.tools[0].title, text: HOME_COPY.tools[0].text, icon: Sparkles, action: "quiz" },
  { title: "Search cards", text: "Check fees, rewards, exclusions and our review.", icon: Search, href: `${process.env.PUBLIC_URL}/catalog/` },
  { title: HOME_COPY.tools[1].title, text: HOME_COPY.tools[1].text, icon: GitCompare, href: `${process.env.PUBLIC_URL}/compare/` },
  { title: "New card launches", text: "See new cards and important benefit changes.", icon: Newspaper, href: `${process.env.PUBLIC_URL}/guides/news/` },
];

const MORE_INTENTS = [
  { title: HOME_COPY.tools[2].title, text: HOME_COPY.tools[2].text, icon: Calculator, href: `${process.env.PUBLIC_URL}/calculator/` },
  { title: HOME_COPY.tools[3].title, text: HOME_COPY.tools[3].text, icon: Wallet, href: `${process.env.PUBLIC_URL}/wallet-picker/` },
  { title: "Reward & transfer partner calculator", text: "Estimate points and compare illustrative redemption values for cards you hold.", icon: ArrowLeftRight, href: `${process.env.PUBLIC_URL}/reward-calculator/` },
  { title: "Check a merchant category code", text: "Search by merchant category or scan a UPI QR code before you pay.", icon: QrCode, href: `${process.env.PUBLIC_URL}/mcc-checker/` },
  { title: "Lounge access & spend checker", text: "Check published lounge quotas, spend windows and eligibility from your saved wallet.", icon: Timer, href: `${process.env.PUBLIC_URL}/lounge-checker/` },
  { title: "Explore restricted-access cards", text: "Understand invite-only, relationship and special-channel cards.", icon: LockKeyhole, href: `${process.env.PUBLIC_URL}/guides/invite-only-credit-cards/` },
  { title: "Browse by issuer", text: "See every catalogued card from each issuer.", icon: Building2, href: `${process.env.PUBLIC_URL}/catalog/#issuers` },
  { title: "Issuer help & card closure", text: "Use verified official support and closure channels.", icon: PhoneCall, href: `${process.env.PUBLIC_URL}/help/issuers/` },
  { title: "Track card changes", text: "Get opt-in alerts for a card, issuer or major update.", icon: Newspaper, href: `${process.env.PUBLIC_URL}/alerts/` },
  { title: "Read credit card guides", text: "Explore sourced shortlists, comparisons and practical card guidance.", icon: BookOpen, href: `${process.env.PUBLIC_URL}/guides/` },
];
const ALL_INTENTS = [...PRIMARY_INTENTS, ...MORE_INTENTS];

export default function Landing({ onStart, onResume, resumeStep, savedResult }) {
  const [catalogStats, setCatalogStats] = useState(CATALOG_STATS);
  const [catalogCards, setCatalogCards] = useState([]);
  const [cardUpdates, setCardUpdates] = useState([]);
  const [featuredPlacements, setFeaturedPlacements] = useState(null);
  const [savedCardName, setSavedCardName] = useState(null);

  useEffect(() => {
    let active = true;
    getCards()
      .then((cards) => {
        if (!active || !Array.isArray(cards)) return;
        setCatalogCards(cards);
        setCatalogStats({
          cards: cards.length,
          issuers: new Set(cards.map((card) => card.issuer).filter(Boolean)).size,
        });
      })
      .catch(() => {});
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    getSiteContent().then((data) => { if (active) setFeaturedPlacements(Array.isArray(data?.featured_cards) ? data.featured_cards : null); }).catch(() => {});
    return () => { active = false; };
  }, []);

  useEffect(() => {
    let active = true;
    getCardUpdates().then((data) => { if (active) setCardUpdates(Array.isArray(data?.updates) ? data.updates : []); }).catch(() => {});
    return () => { active = false; };
  }, []);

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
    <div className="ciq-shell pb-10">
      <header className="ciq-container ciq-container--wide py-3 sm:py-5">
        <Logo size="md" />
      </header>
      <CustomerNav />

      <main>
      {/* Hero */}
      <section className="ciq-container ciq-container--reading pt-6 text-center ciq-fade-up lg:pt-12">
        <div
          className="mx-auto mb-5 inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold"
          style={{ background: "linear-gradient(90deg,#eeeaff,#e4faf6)", color: "var(--ciq-teal)" }}
        >
          <Sparkles className="h-3.5 w-3.5" /> Clear comparisons. Honest trade-offs. Built around you.
        </div>
        <h1 className="font-display text-[34px] leading-[1.1] font-extrabold sm:text-5xl lg:text-6xl" style={{ color: "var(--ciq-ink)" }}>
          {HOME_COPY.headline}
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-[15px] leading-relaxed sm:text-base" style={{ color: "var(--ciq-ink-soft)" }}>
          {HOME_COPY.subheadline.replace('{cards}', catalogStats.cards).replace('{issuers}', catalogStats.issuers)}
        </p>

        {resumeStep && (
          <button
            onClick={onResume}
            className="ciq-press mx-auto mt-3 flex w-full max-w-xl items-center justify-center gap-2 rounded-2xl border bg-white py-3 text-sm font-semibold"
            style={{ borderColor: "var(--ciq-teal-600)", color: "var(--ciq-teal)" }}
          >
            Resume where you left off · Question {resumeStep}
          </button>
        )}
        {savedResult?.resultId && (
          <a href={`${process.env.PUBLIC_URL}/#/r/${savedResult.resultId}`} className="ciq-press mx-auto mt-3 flex w-full max-w-xl items-center justify-center gap-2 rounded-2xl border bg-white py-3 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}>
            Open saved result{savedCardName ? ` · ${savedCardName}` : ""}
          </a>
        )}
        <div className="mx-auto mt-6 flex max-w-xs flex-col justify-center gap-3 sm:max-w-none sm:flex-row sm:flex-wrap">
          <button type="button" onClick={onStart} className="ciq-press ciq-primary-gradient rounded-full px-4 py-3 font-semibold text-white sm:px-6">
            {resumeStep ? "Start a new questionnaire" : HOME_COPY.primaryCta}
          </button>
          <a href={`${process.env.PUBLIC_URL}/compare/`} className="rounded-full border bg-white px-4 py-3 font-semibold sm:px-6">{HOME_COPY.secondaryCta}</a>
        </div>
        <p className="mx-auto mt-3 max-w-xl text-[13px] leading-relaxed" style={{ color: "var(--ciq-ink-soft)" }}>About a minute to enter your preferences. Savings and approval depend on your spending and issuer terms.</p>
        <div className="ciq-soft-glow mx-auto mt-6 grid max-w-2xl divide-y overflow-hidden rounded-2xl border bg-white/90 text-left backdrop-blur sm:grid-cols-3 sm:divide-x sm:divide-y-0 sm:text-center" style={{ borderColor: "var(--ciq-line)" }}>
          {HOME_COPY.pillars.map(([value, label]) => [value.replace('{cards}', catalogStats.cards), label]).map(([value, label]) => (
            <div key={label} className="ciq-stat px-4 py-3">
              <div className="font-display text-base font-extrabold" style={{ color: "var(--ciq-ink)" }}>{value}</div>
              <div className="mt-0.5 text-[13px] leading-snug" style={{ color: "var(--ciq-ink-soft)" }}>{label}</div>
            </div>
          ))}
        </div>

        <div className="mt-6 flex flex-col justify-center gap-2 sm:flex-row sm:flex-wrap sm:gap-x-6">
          {TRUST_POINTS.map((t) => {
            const Icon = ICONS[t.icon];
            return (
              <div key={t.text} className="ciq-trust-point flex items-center justify-center gap-2 text-sm font-medium" style={{ color: "var(--ciq-ink)" }}>
                <Icon className="h-4 w-4" style={{ color: "var(--ciq-teal-600)" }} />
                {t.text}
              </div>
            );
          })}
        </div>

      </section>

      <section className="ciq-container ciq-container--wide mt-10" aria-labelledby="guide-links">
        <h2 id="guide-links" className="font-display text-2xl font-extrabold">Compare fees and rewards</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {HOME_COPY.research.map(([title, path]) => (
            <a key={path} href={process.env.PUBLIC_URL + path} className="rounded-xl border bg-white p-4 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-teal)" }}>{title} →</a>
          ))}
        </div>
      </section>
      <FeaturedCards cards={catalogCards} updates={cardUpdates} placements={featuredPlacements} news={CARD_NEWS} />

      <section className="ciq-container ciq-container--wide mt-12" aria-labelledby="homepage-discovery-title">
        <h2 id="homepage-discovery-title" className="font-display text-2xl font-extrabold" style={{ color: "var(--ciq-ink)" }}>Explore popular cards and comparisons</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ...TOP_COMPARISON_LINKS.map((item) => <a key={`comparison-${item.slug}`} href={`${process.env.PUBLIC_URL}/compare/${item.slug}/`} className="rounded-xl border bg-white p-4 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}>{item.label}</a>),
            ...catalogCards.filter((card) => card.id).slice(0, 4).map((card) => <a key={`card-${card.id}`} href={`${process.env.PUBLIC_URL}/cards/${card.id}/`} className="rounded-xl border bg-white p-4 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}>{card.name} card details</a>),
          ]}
        </div>
      </section>

      <section className="ciq-container ciq-container--wide mt-8" aria-labelledby="topic-clusters-title">
        <h2 id="topic-clusters-title" className="font-display text-2xl font-extrabold" style={{ color: "var(--ciq-ink)" }}>Explore credit card topics</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <a href={`${process.env.PUBLIC_URL}/categories/cashback/`} className="rounded-xl border bg-white p-4 text-sm" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}><strong className="block">Cashback cards</strong><span>Compare cashback rates, annual fees and monthly reward caps.</span></a>
          <a href={`${process.env.PUBLIC_URL}/lounges/`} className="rounded-xl border bg-white p-4 text-sm" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}><strong className="block">Travel and lounge cards</strong><span>Check lounge access, spend criteria and travel rewards.</span></a>
          <a href={`${process.env.PUBLIC_URL}/categories/online-shopping/`} className="rounded-xl border bg-white p-4 text-sm" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}><strong className="block">Shopping and UPI cards</strong><span>Explore co-branded shopping, online and UPI card benefits.</span></a>
          <a href={`${process.env.PUBLIC_URL}/compare/`} className="rounded-xl border bg-white p-4 text-sm" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}><strong className="block">Card-vs-card comparisons</strong><span>See side-by-side fees, rewards and issuer conditions.</span></a>
          <a href={`${process.env.PUBLIC_URL}/calculator/`} className="rounded-xl border bg-white p-4 text-sm" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}><strong className="block">Annual fee and reward calculator</strong><span>Estimate rewards after renewal fees, before GST.</span></a>
          <a href={`${process.env.PUBLIC_URL}/reward-calculator/`} className="rounded-xl border bg-white p-4 text-sm" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}><strong className="block">Points and transfer calculator</strong><span>Compare illustrative reward and travel-transfer values.</span></a>
          <a href={`${process.env.PUBLIC_URL}/lounge-checker/`} className="rounded-xl border bg-white p-4 text-sm" style={{ borderColor: "var(--ciq-line)", color: "var(--ciq-ink)" }}><strong className="block">Lounge access checker</strong><span>Check spend thresholds, visit caps and issuer-defined windows.</span></a>
        </div>
        <p className="mt-3 text-xs" style={{ color: "var(--ciq-ink-soft)" }}>Our card facts come from dated issuer sources. <a href={`${process.env.PUBLIC_URL}/methodology/`} className="font-semibold underline">Read the research and value methodology</a>.</p>
      </section>

      <section className="ciq-container ciq-container--wide mt-12">
        <div className="text-center">
          <div className="text-xs font-bold uppercase tracking-wider" style={{ color: "var(--ciq-teal)" }}>Start with what you need</div>
          <h2 className="mt-2 font-display text-2xl font-extrabold" style={{ color: "var(--ciq-ink)" }}>What would you like to do?</h2>
          <p className="mx-auto mt-2 max-w-md text-sm" style={{ color: "var(--ciq-ink-soft)" }}>Find a card, check one you have heard about, compare options or see what is new.</p>
        </div>
        <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {ALL_INTENTS.map((intent) => {
            const Icon = intent.icon;
            const content = <><span className="grid h-10 w-10 flex-shrink-0 place-items-center rounded-xl" style={{ background: "#eeeaff", color: "#5142d8" }}><Icon className="h-5 w-5" /></span><span><span className="block text-sm font-bold" style={{ color: "var(--ciq-ink)" }}>{intent.title}</span><span className="mt-0.5 block text-xs leading-relaxed" style={{ color: "var(--ciq-ink-soft)" }}>{intent.text}</span></span><ArrowRight className="ml-auto h-4 w-4 flex-shrink-0" style={{ color: "var(--ciq-teal)" }} /></>;
            if (intent.action === "quiz") return <button key={intent.title} type="button" onClick={resumeStep ? onResume : onStart} className="ciq-press flex w-full items-center gap-3 rounded-2xl border bg-white p-4 text-left" style={{ borderColor: "var(--ciq-line)" }}>{content}</button>;
            return <a key={intent.title} href={intent.href} className="ciq-press flex items-center gap-3 rounded-2xl border bg-white p-4 text-left" style={{ borderColor: "var(--ciq-line)" }}>{content}</a>;
          })}
        </div>
      </section>

      <div className="mt-8 flex justify-center">
        <button
          type="button"
          onClick={resumeStep ? onResume : onStart}
          className="ciq-press ciq-primary-gradient ciq-soft-glow inline-flex items-center justify-center gap-2 rounded-full px-5 py-3.5 text-sm font-semibold text-white sm:px-6 sm:text-base"
          aria-label="Find my best card"
        >
          Find my best card <ArrowRight className="h-5 w-5" />
        </button>
      </div>
      </main>
    </div>
  );
}
