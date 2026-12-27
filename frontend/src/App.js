import { lazy, Suspense, useState, useEffect, useRef } from "react";
import "./App.css";
import { HashRouter, Routes, Route } from "react-router-dom";
import Landing from "./components/Landing";
import Quiz from "./components/Quiz";
import CustomerFooter from "./components/CustomerFooter";
import CustomerNav from "./components/CustomerNav";
import Logo from "./components/Logo";
import { submitQuiz } from "./api";
import { Loader2 } from "lucide-react";
import { recordProductEvent } from "./productAnalytics";

const Result = lazy(() => import("./components/Result"));
const SharedResult = lazy(() => import("./components/SharedResult"));
const Admin = lazy(() => import("./components/Admin"));
const CardReview = lazy(() => import("./components/CardReview"));
const CardExplorer = lazy(() => import("./components/CardExplorer"));
const ValueCalculator = lazy(() => import("./components/ValueCalculator"));
const IssuerHelp = lazy(() => import("./components/IssuerHelp"));
const CardAlerts = lazy(() => import("./components/CardAlerts"));
const CardAlertUnsubscribe = lazy(() => import("./components/CardAlertUnsubscribe"));
const PurchaseOptimizer = lazy(() => import("./components/PurchaseOptimizer"));
const RewardCalculator = lazy(() => import("./components/RewardCalculator"));
const MccChecker = lazy(() => import("./components/MccChecker"));
const WalletPicker = lazy(() => import("./components/WalletPicker"));
const LoungeChecker = lazy(() => import("./components/LoungeChecker"));
const CardUpdates = lazy(() => import("./components/CardUpdates"));
const RestrictedCards = lazy(() => import("./components/RestrictedCards"));

const ANALYZE_STEPS = [
  "Understanding your priorities and spending",
  "Comparing fees and waiver thresholds",
  "Checking reward caps and exclusions",
  "Reviewing eligibility indicators",
  "Choosing your best card option",
];

function isEmbeddedRoute() {
  const hashQuery = window.location.hash.includes("?") ? window.location.hash.split("?")[1] : "";
  const params = new URLSearchParams(hashQuery || window.location.search);
  return params.get("embedded") === "1";
}

function Analyzing({ onHome, embedded = false }) {
  const [i, setI] = useState(0);
  const [waking, setWaking] = useState(false);
  useEffect(() => {
    const t = setInterval(() => setI((x) => (x < ANALYZE_STEPS.length - 1 ? x + 1 : x)), 650);
    const slow = setTimeout(() => setWaking(true), 6000);
    return () => { clearInterval(t); clearTimeout(slow); };
  }, []);
  return (
    <div className="ciq-shell">
      {!embedded && <header className="ciq-container ciq-container--wide py-5"><Logo size="md" onClick={onHome} /></header>}
      {!embedded && <CustomerNav onHome={onHome} />}
      <main className={`grid place-items-center ${embedded ? "py-12" : "min-h-[65vh]"}`}>
      <div className="ciq-container text-center">
        <div className="relative mx-auto grid h-24 w-24 place-items-center">
          <span className="absolute h-24 w-24 rounded-full ciq-ring" style={{ background: "rgba(8,98,208,0.18)" }} />
          <span className="absolute h-24 w-24 rounded-full ciq-ring" style={{ background: "rgba(8,98,208,0.12)", animationDelay: "0.5s" }} />
          <span className="grid h-16 w-16 place-items-center rounded-full text-white" style={{ background: "linear-gradient(140deg,#2a8cff,#0a3f91)" }}>
            <Loader2 className="h-7 w-7 ciq-spin" />
          </span>
        </div>
        <h2 className="mt-8 font-display text-xl font-extrabold" style={{ color: "var(--ciq-ink)" }}>
          Finding the best card for your needs…
        </h2>
        <p role="status" className="mt-2 text-sm font-medium transition-all" style={{ color: "var(--ciq-teal)" }}>
          {ANALYZE_STEPS[i]}
        </p>
        {waking && <p className="mx-auto mt-3 max-w-sm text-xs leading-relaxed" style={{ color: "var(--ciq-ink-soft)" }}>This is taking a little longer than usual. We’re still comparing your answers.</p>}
      </div>
      </main>
    </div>
  );
}

function RouteLoading() {
  return (
    <main className="grid min-h-[60vh] place-items-center px-5">
      <p role="status" className="text-sm font-medium" style={{ color: "var(--ciq-ink-soft)" }}>
        Loading this FindMyBest.cards page…
      </p>
    </main>
  );
}

function QuizApp({ startAtQuiz = false }) {
  const requestSequence = useRef(0);
  const embedded = startAtQuiz && isEmbeddedRoute();
  const [quizKey, setQuizKey] = useState(0);
  const [screen, setScreen] = useState(startAtQuiz ? "quiz" : "landing"); // landing | quiz | analyzing | result
  const [answers, setAnswers] = useState(null);
  const [scored, setScored] = useState(null);
  const [resultId, setResultId] = useState(null);
  const [ownerToken, setOwnerToken] = useState(null);
  const [error, setError] = useState(null);
  const [refining, setRefining] = useState(false);
  const [savedResult, setSavedResult] = useState(() => {
    try { return JSON.parse(localStorage.getItem("ciq_saved_result") || "null"); } catch (e) { return null; }
  });
  const [savedProgress, setSavedProgress] = useState(() => {
    try { return JSON.parse(localStorage.getItem("ciq_quiz_progress") || "null"); } catch (e) { return null; }
  });

  useEffect(() => {
    window.scrollTo(0, 0);
  }, [screen]);

  useEffect(() => {
    recordProductEvent(startAtQuiz ? "quiz_started" : "landing_view");
  }, [startAtQuiz]);

  const clearProgress = () => {
    try { localStorage.removeItem("ciq_quiz_progress"); } catch (e) {}
    setSavedProgress(null);
  };

  const storeOwnerToken = (id, token) => {
    setOwnerToken(token || null);
    if (id && token) {
      try { sessionStorage.setItem(`ciq_result_owner_${id}`, token); } catch (e) {}
    }
  };

  const startFresh = () => {
    clearProgress();
    const alreadyOnQuiz = window.location.hash.startsWith("#/quiz");
    if (alreadyOnQuiz || embedded) {
      recordProductEvent("quiz_started");
    } else {
      window.location.hash = "#/quiz";
    }
    setQuizKey((value) => value + 1);
    setScreen("quiz");
  };

  const resumeQuiz = () => {
    if (!embedded && !window.location.hash.startsWith("#/quiz")) {
      window.location.hash = "#/quiz";
    }
    setScreen("quiz");
  };

  const exitToLanding = () => {
    requestSequence.current += 1;
    if (embedded) {
      clearProgress();
      setQuizKey((value) => value + 1);
      setScreen("quiz");
      return;
    }
    // keep saved progress so the user can resume
    try { setSavedProgress(JSON.parse(localStorage.getItem("ciq_quiz_progress") || "null")); } catch (e) {}
    setScreen("landing");
    if (window.location.hash.startsWith("#/quiz")) window.location.hash = "#/";
  };

  const handleQuizComplete = async (ans) => {
    const request = ++requestSequence.current;
    setAnswers(ans);
    setError(null);
    setScreen("analyzing");
    try {
      const [data] = await Promise.all([
        submitQuiz(ans),
        new Promise((resolve) => setTimeout(resolve, 450)),
      ]);
      if (request !== requestSequence.current) return;
      if (!data?.scored?.length) {
        throw new Error("The matching service returned no recommendations.");
      }
      clearProgress();
      setScored(data.scored);
      setResultId(data.result_id);
      storeOwnerToken(data.result_id, data.owner_token);
      recordProductEvent("result_viewed", data.result_id);
      setScreen("result");
    } catch (e) {
      if (request !== requestSequence.current) return;
      setError("We couldn't reach the recommendation service. Please try again.");
      setScreen("quiz");
    }
  };

  const restart = () => {
    setAnswers(null);
    setScored(null);
    setResultId(null);
    setOwnerToken(null);
    setError(null);
    clearProgress();
    if (embedded) {
      setQuizKey((value) => value + 1);
      setScreen("quiz");
      return;
    }
    setScreen("landing");
    if (window.location.hash.startsWith("#/quiz")) window.location.hash = "#/";
  };

  const refineResult = async (changes) => {
    const request = ++requestSequence.current;
    setError(null);
    setRefining(true);
    try {
      const nextAnswers = { ...answers, ...changes };
      const data = await submitQuiz(nextAnswers);
      if (request !== requestSequence.current) return false;
      if (!data?.scored?.length) throw new Error("No recommendations returned");
      setAnswers(nextAnswers); setScored(data.scored); setResultId(data.result_id);
      storeOwnerToken(data.result_id, data.owner_token);
      recordProductEvent("result_viewed", data.result_id);
      window.scrollTo({ top: 0, behavior: "smooth" });
      return true;
    } catch (e) {
      if (request !== requestSequence.current) return false;
      setError("We couldn't update your recommendation. Your previous result is still available. Please try again.");
      return false;
    } finally { setRefining(false); }
  };

  const saveResult = (name) => {
    const saved = { resultId, cardName: name, savedAt: new Date().toISOString() };
    try { localStorage.setItem("ciq_saved_result", JSON.stringify(saved)); } catch (e) {}
    setSavedResult(saved);
  };

  const hasResume = savedProgress && savedProgress.answers && Object.keys(savedProgress.answers).length > 0;

  return (
    <>
      {screen === "landing" && (
        <Landing
          onStart={startFresh}
          onResume={resumeQuiz}
          resumeStep={hasResume ? (savedProgress.step || 0) + 1 : null}
          savedResult={savedResult}
        />
      )}
      {screen === "quiz" && <Quiz key={quizKey} onComplete={handleQuizComplete} onExit={exitToLanding} error={error} embedded={embedded} />}
      {screen === "analyzing" && <Analyzing onHome={exitToLanding} embedded={embedded} />}
      {screen === "result" && scored && (
        <>
          {error && <p role="alert" className="ciq-container px-5 py-4 text-sm">{error}</p>}
          <Suspense fallback={<RouteLoading />}>
            <Result scored={scored} resultId={resultId} ownerToken={ownerToken} answers={answers} refining={refining} onRefine={refineResult} onSaveResult={saveResult} onRestart={restart} embedded={embedded} />
          </Suspense>
        </>
      )}
    </>
  );
}

function PageNotFound() {
  return (
    <div className="ciq-shell">
      <header className="ciq-container ciq-container--wide py-5"><Logo /></header>
      <CustomerNav />
      <main className="ciq-container py-16 text-center">
        <h1 className="font-display text-3xl font-extrabold">Page not found</h1>
        <p className="mt-3">Check the link or start a new search.</p>
        <div className="mt-6 flex flex-wrap justify-center gap-4 font-semibold">
          <a className="rounded-full border bg-white px-5 py-3" href={`${process.env.PUBLIC_URL}/`}>Back to home</a>
          <a className="ciq-primary-gradient rounded-full px-5 py-3 text-white" href={`${process.env.PUBLIC_URL}/catalog/`}>Browse cards</a>
        </div>
      </main>
    </div>
  );
}

function skipToContent(event) {
  // HashRouter owns the fragment. Move focus without navigating to another route.
  event.preventDefault();
  const target = document.querySelector(".App main, .App .main-navigation + section, .App h1");
  if (!target) return;
  target.tabIndex = -1;
  target.focus({ preventScroll: true });
  target.scrollIntoView({ block: "start" });
}

function App() {
  return (
    <div className="App">
      <HashRouter>
        <a className="ciq-skip" href="#main" onClick={skipToContent}>Skip to content</a>
        <Suspense fallback={<RouteLoading />}>
          <Routes>
            <Route path="/" element={<QuizApp key="home" />} />
            <Route path="/quiz" element={<QuizApp key="quiz" startAtQuiz />} />
            <Route path="/r/:resultId" element={<SharedResult />} />
            <Route path="/admin" element={<Admin />} />
            <Route path="/review/:token" element={<CardReview />} />
            <Route path="/cards" element={<CardExplorer />} />
            <Route path="/cards/:cardId" element={<CardExplorer />} />
            <Route path="/calculator" element={<ValueCalculator />} />
            <Route path="/help/issuers" element={<IssuerHelp />} />
            <Route path="/alerts" element={<CardAlerts />} />
            <Route path="/alerts/unsubscribe" element={<CardAlertUnsubscribe />} />
            <Route path="/wallet-optimizer" element={<PurchaseOptimizer />} />
            <Route path="/reward-calculator" element={<RewardCalculator />} />
            <Route path="/mcc-checker" element={<MccChecker />} />
            <Route path="/wallet-picker" element={<WalletPicker />} />
            <Route path="/lounge-checker" element={<LoungeChecker />} />
            <Route path="/updates" element={<CardUpdates />} />
            <Route path="/restricted-cards" element={<RestrictedCards />} />
            <Route path="*" element={<PageNotFound />} />
          </Routes>
        </Suspense>
        <CustomerFooter />
      </HashRouter>
    </div>
  );
}

export default App;
