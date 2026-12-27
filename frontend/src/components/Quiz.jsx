import CustomerNav from "./CustomerNav";
import React, { useState, useEffect, useRef } from "react";
import { ArrowLeft, Check } from "lucide-react";
import Logo from "./HeaderBrand";
import { QUIZ_QUESTIONS } from "../mock/mock";

export default function Quiz({ onComplete, onExit, error, embedded = false }) {
  const [saved] = useState(() => {
    try {
      const progress = JSON.parse(localStorage.getItem("ciq_quiz_progress") || "null");
      if (Number.isInteger(progress?.step) && QUIZ_QUESTIONS[progress.step]) return progress;
    } catch (e) { /* Storage can be unavailable in private browsing. */ }
    return null;
  });
  const [step, setStep] = useState(saved?.step ?? 0);
  const [answers, setAnswers] = useState(saved?.answers || {});
  const advanceTimer = useRef(null);
  const heading = useRef(null);
  const q = QUIZ_QUESTIONS[step];
  const total = QUIZ_QUESTIONS.length;
  const selected = answers[q.id];
  const progress = ((step + (selected ? 1 : 0)) / total) * 100;

  useEffect(() => {
    if (embedded) return undefined;
    const previousTitle = document.title;
    document.title = "Credit Card Finder Quiz | FindMyBest.cards";
    return () => { document.title = previousTitle; };
  }, [embedded]);

  useEffect(() => {
    try { localStorage.setItem("ciq_quiz_progress", JSON.stringify({ step, answers })); } catch (e) {}
  }, [step, answers]);

  useEffect(() => () => clearTimeout(advanceTimer.current), []);

  useEffect(() => {
    // The previous option is removed on every step, often below the fold.
    heading.current?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }, [step]);

  const select = (value) => {
    const updated = { ...answers, [q.id]: value };
    setAnswers(updated);
    clearTimeout(advanceTimer.current);
    advanceTimer.current = setTimeout(() => {
      if (step === total - 1) onComplete(updated);
      else setStep((current) => current + 1);
    }, 360);
  };

  const back = () => {
    clearTimeout(advanceTimer.current);
    if (step === 0) {
      onExit();
    } else {
      setStep((s) => s - 1);
    }
  };

  return (
    <div className={`ciq-shell flex flex-col ${embedded ? "pb-6" : "min-h-screen pb-10"}`}>
      {embedded ? (
        <div className="ciq-container flex items-center justify-between pt-4 pb-3">
          {step > 0 ? (
            <button onClick={back} aria-label="Previous question" className="ciq-press grid h-10 w-10 place-items-center rounded-full border bg-white" style={{ borderColor: "var(--ciq-line)" }}>
              <ArrowLeft className="h-4 w-4" style={{ color: "var(--ciq-ink)" }} />
            </button>
          ) : <span className="text-xs font-semibold uppercase tracking-wide" style={{ color: "var(--ciq-ink-soft)" }}>6 quick questions</span>}
          <span className="text-sm font-semibold" style={{ color: "var(--ciq-ink-soft)" }}>{step + 1}/{total}</span>
        </div>
      ) : (
        <>
          <header className="ciq-container ciq-container--wide flex items-center justify-between py-5">
            <button onClick={back} aria-label={step === 0 ? "Back to home" : "Previous question"} className="ciq-press grid h-11 w-11 place-items-center rounded-full border bg-white" style={{ borderColor: "var(--ciq-line)" }}>
              <ArrowLeft className="h-4 w-4" style={{ color: "var(--ciq-ink)" }} />
            </button>
            <Logo size="md" onClick={onExit} />
            <span className="text-sm font-semibold" style={{ color: "var(--ciq-ink-soft)" }}>{step + 1}/{total}</span>
          </header>
          <CustomerNav onHome={onExit} />
        </>
      )}

      <div className="ciq-container">
        <div className="ciq-track" role="progressbar" aria-label="Card finder progress" aria-valuemax={total} aria-valuenow={step + (selected ? 1 : 0)} aria-valuetext={`Question ${step + 1} of ${total}`}><div className="ciq-track-fill" style={{ width: `${progress}%` }} /></div>
      </div>

      <main key={q.id} className="ciq-container flex-1 pt-5 ciq-fade-up">
        {embedded ? (
          <h2 ref={heading} tabIndex={-1} className="font-display text-[26px] leading-tight font-extrabold outline-none" style={{ color: "var(--ciq-ink)" }}>
            <span className="sr-only">Question {step + 1} of {total}. </span>{q.title}
          </h2>
        ) : (
          <h1 ref={heading} tabIndex={-1} className="font-display text-[26px] leading-tight font-extrabold outline-none" style={{ color: "var(--ciq-ink)" }}>
            <span className="sr-only">Question {step + 1} of {total}. </span>{q.title}
          </h1>
        )}
        <p className="mt-2 text-sm" style={{ color: "var(--ciq-ink-soft)" }}>{q.subtitle}</p>
        {error && step === (saved?.step ?? 0) && <div role="alert" className="mt-3 rounded-xl px-3 py-2 text-sm" style={{ background: "#fdecec", color: "#96332f" }}>
          {error}
          {step === total - 1 && selected && <button type="button" className="ml-2 min-h-11 font-bold underline" onClick={() => { clearTimeout(advanceTimer.current); onComplete(answers); }}>Retry with these answers</button>}
        </div>}
        <p className="mt-3 text-xs font-medium" style={{ color: "var(--ciq-ink-soft)" }}>
          {step === total - 1 ? "Select an answer to see your matches" : "Select an answer to continue automatically"}
        </p>

        <div className="mt-4 space-y-3">
          {q.options.map((opt) => {
            const active = selected === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                aria-pressed={active}
                onClick={() => select(opt.value)}
                className="ciq-card-hover ciq-press w-full rounded-2xl border bg-white p-4 text-left"
                style={{
                  borderColor: active ? "var(--ciq-teal-600)" : "var(--ciq-line)",
                  boxShadow: active ? "0 0 0 3px rgba(8,98,208,0.16), 0 10px 24px -20px rgba(17,19,24,.24)" : "0 2px 10px -6px rgba(17,19,24,0.06)",
                }}
              >
                <div className="flex items-center justify-between">
                  <span className="font-display text-base font-bold" style={{ color: "var(--ciq-ink)" }}>{opt.label}</span>
                  <span
                    className="grid h-6 w-6 place-items-center rounded-full border-2 transition-colors"
                    style={{
                      borderColor: active ? "var(--ciq-teal-600)" : "#d5dbe6",
                      background: active ? "var(--ciq-teal-600)" : "transparent",
                    }}
                  >
                    {active && <Check className="h-3.5 w-3.5 text-white" />}
                  </span>
                </div>
                {opt.perks && opt.perks.length > 0 && (
                  <ul className="mt-2 space-y-1">
                    {opt.perks.map((p) => (
                      <li key={p} className="flex items-center gap-1.5 text-xs" style={{ color: "var(--ciq-ink-soft)" }}>
                        <Check className="h-3 w-3 flex-shrink-0" style={{ color: "var(--ciq-teal-400)" }} /> {p}
                      </li>
                    ))}
                  </ul>
                )}
              </button>
            );
          })}
        </div>
      </main>
    </div>
  );
}
