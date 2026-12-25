import CustomerNav from "./CustomerNav";
import React, { useEffect, useState } from "react";
import { ArrowLeft, Bell, ExternalLink, Newspaper } from "lucide-react";
import { Link } from "react-router-dom";
import { getCardUpdates } from "../api";
import { formatCustomerDate } from "../formatDate";
import Logo from "./HeaderBrand";

const LABELS = { launch: "New launch", "fee-change": "Fee change", "reward-change": "Reward change", devaluation: "Devaluation", "benefit-change": "Benefit change", discontinued: "Discontinued" };

export default function CardUpdates() {
  const [updates, setUpdates] = useState([]);
  const [error, setError] = useState("");
  useEffect(() => { getCardUpdates().then((data) => setUpdates(data.updates || [])).catch(() => setError("We couldn’t load card updates.")); }, []);

  return <div className="ciq-shell min-h-screen pb-16">
    <header className="ciq-container ciq-container--wide flex items-center justify-between py-5"><Logo size="md" /><Link to="/" className="rounded-full border bg-white px-3 py-2 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)" }}><ArrowLeft className="mr-1 inline h-4 w-4" /> Home</Link></header>
      <CustomerNav />
    <main className="ciq-container max-w-2xl">
      <section className="pt-4 text-center">
        <Newspaper className="mx-auto h-10 w-10" style={{ color: "var(--ciq-teal)" }} />
        <h1 className="mt-3 font-display text-3xl font-extrabold">Credit card launches and changes</h1>
        <p className="mt-2 text-sm" style={{ color: "var(--ciq-ink-soft)" }}>See newly launched cards and important changes to fees, rewards and benefits. Every update links to an official source.</p>
        <Link to="/alerts" className="mt-4 inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-semibold text-white" style={{ background: "var(--ciq-teal-600)" }}><Bell className="h-4 w-4" /> Track changes</Link>
      </section>
      {error && <p role="alert" className="mt-6 text-center text-sm">{error}</p>}
      <div className="mt-7 space-y-4">
        {!error && updates.length === 0 && <div className="rounded-2xl border bg-white p-6 text-center text-sm">There are no published card updates yet.</div>}
        {updates.map((item) => <article key={item.campaign_id} className="rounded-2xl border bg-white p-5" style={{ borderColor: "var(--ciq-line)" }}>
          <div className="flex flex-wrap items-center justify-between gap-2"><span className="rounded-full px-2.5 py-1 text-[10px] font-bold uppercase" style={{ background: item.change_type === "devaluation" ? "#fff3cd" : "#eef9f6", color: "var(--ciq-ink)" }}>{LABELS[item.change_type] || item.change_type}</span><span className="text-xs" style={{ color: "var(--ciq-ink-soft)" }}>{item.effective_date ? `Effective ${formatCustomerDate(item.effective_date)}` : `Published ${formatCustomerDate(item.created_at)}`}</span></div>
          <h2 className="mt-3 font-display text-lg font-extrabold">{item.title}</h2>
          <p className="mt-1 text-xs font-semibold" style={{ color: "var(--ciq-teal)" }}>{item.card_name} · {item.issuer}</p>
          <p className="mt-3 text-sm leading-relaxed">{item.summary}</p>
          <div className="mt-4 flex gap-3"><Link to={`/cards/${item.card_id}/`} className="text-sm font-semibold underline">Card details</Link><a href={item.source_url} target="_blank" rel="noreferrer" className="text-sm font-semibold underline">Official source <ExternalLink className="inline h-3.5 w-3.5" /></a></div>
        </article>)}
      </div>
    </main>
  </div>;
}
