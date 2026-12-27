import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, Camera, CameraOff, Search, ShieldCheck, Upload, QrCode } from "lucide-react";
import { Link } from "react-router-dom";
import { getMccByCode, searchMccCodes } from "../data/indianMccCodes";
import { decodeQrImage, getQrDecoder, parseQrMccPayload } from "../utils/qrMccParser";
import CustomerNav from "./CustomerNav";
import Logo from "./HeaderBrand";

const PUBLIC_ORIGIN = "https://findmybest.cards";
const BASE = process.env.PUBLIC_URL || "";
const categoryTags = {
  Grocery: ["grocery", "shopping"], Dining: ["dining", "food", "shopping"], Travel: ["travel", "lounge", "forex"],
  Telecom: ["utility", "online"], Electronics: ["shopping", "online"], Retail: ["shopping", "online"],
  Fuel: ["fuel"], Utilities: ["utility"], Rent: ["utility"], Education: ["education"], Medical: ["medical"],
  Transport: ["travel"], Insurance: ["insurance", "utility"],
};

export default function MccChecker() {
  const embedded = typeof window !== "undefined" && new URLSearchParams(window.location.hash.split("?")[1] || "").get("embedded") === "1";
  const [payloadText, setPayloadText] = useState("");
  const [result, setResult] = useState(null);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [textError, setTextError] = useState("");
  const [searchHint, setSearchHint] = useState("");
  const [starting, setStarting] = useState(false);
  const resultRef = useRef(null);
  useEffect(() => {
    if (result) resultRef.current?.focus();
  }, [result]);
  const [cameraError, setCameraError] = useState("");
  const [cameraOn, setCameraOn] = useState(false);
  const [dragging, setDragging] = useState(false);
  const [cards, setCards] = useState([]);
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const frameRef = useRef(0);
  const scanCanvas = useRef(null);
  const lastScanRef = useRef(0);

  useEffect(() => {
    let alive = true;
    fetch(`${BASE}/cards-catalog-summary.json`).then((response) => response.ok ? response.json() : []).then((data) => {
      if (alive) setCards(Array.isArray(data) ? data : []);
    }).catch(() => {});
    return () => { alive = false; };
  }, []);

  const stopCamera = useCallback(() => {
    cancelAnimationFrame(frameRef.current);
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setCameraOn(false);
  }, []);

  useEffect(() => () => {
    cancelAnimationFrame(frameRef.current);
    streamRef.current?.getTracks().forEach((track) => track.stop());
  }, []);

  const applyPayload = useCallback((text) => {
    const parsed = parseQrMccPayload(text);
    setPayloadText(text);
    setError("");
    setSearchHint("");
    stopCamera();
    if (["empty", "unrecognized"].includes(parsed.status)) {
      setResult(null);
      setTextError(parsed.status === "empty" ? "Paste QR text before reading it." : "This text doesn’t look like a UPI or BharatQR code. To check a four-digit MCC, use the search below.");
      return parsed;
    }
    setTextError("");
    setResult({ payload: parsed, record: parsed.mcc ? getMccByCode(parsed.mcc) : null });
    return parsed;
  }, [stopCamera]);

  const readImage = async (file) => {
    setError("");
    stopCamera();
    setResult(null);
    setTextError("");
    try { applyPayload(await decodeQrImage(file)); }
    catch (decodeError) { setError(decodeError.message || "Could not read this image."); }
  };

  const detectWithJsQr = useCallback(async () => {
    const video = videoRef.current;
    const canvas = scanCanvas.current;
    if (!video || !canvas || video.readyState < 2 || !cameraOn) return;
    const now = Date.now();
    if (now - lastScanRef.current >= 250) {
      lastScanRef.current = now;
      const scale = Math.min(1, 1000 / video.videoWidth);
      canvas.width = Math.max(1, Math.round(video.videoWidth * scale));
      canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
      const context = canvas.getContext("2d", { willReadFrequently: true });
      context.drawImage(video, 0, 0, canvas.width, canvas.height);
      try {
        const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
        const jsQR = await getQrDecoder();
        const decoded = jsQR(pixels.data, pixels.width, pixels.height, { inversionAttempts: "dontInvert" });
        if (decoded?.data) {
          applyPayload(decoded.data);
          return;
        }
      } catch { /* Keep scanning; unsupported frames are transient. */ }
    }
    frameRef.current = requestAnimationFrame(detectWithJsQr);
  }, [applyPayload, cameraOn]);

  useEffect(() => {
    if (cameraOn) frameRef.current = requestAnimationFrame(detectWithJsQr);
    return () => cancelAnimationFrame(frameRef.current);
  }, [cameraOn, detectWithJsQr]);

  const startCamera = async () => {
    setCameraError("");
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError("Camera scanning is unavailable in this browser or page context. Upload a QR image or paste its text instead.");
      return;
    }
    setStarting(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 } } });
      if (!videoRef.current) {
        stream.getTracks().forEach(track => track.stop());
        return;
      }
      streamRef.current = stream;
      videoRef.current.srcObject = stream;
      await videoRef.current.play();
      setCameraOn(true);
    } catch (cameraException) {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      setCameraOn(false);
      setCameraError(cameraException?.name === "NotAllowedError" || cameraException?.name === "PermissionDeniedError"
        ? "Camera permission was denied. You can still upload an image or paste QR text; no camera data leaves this device."
        : "Could not start the camera. Check browser permissions and use HTTPS, or choose an image instead.");
    } finally {
      setStarting(false);
    }
  };

  const matches = useMemo(() => query.trim() ? searchMccCodes(query, 1000) : [], [query]);
  const recommendations = useMemo(() => {
    const record = result?.record;
    if (!record) return [];
    const tags = categoryTags[record.bucket] || [];
    return cards.filter((card) => card.active !== false && card.applicationsOpen === true && card.recommendationEligible !== false && (card.bestFor || []).some((tag) => tags.includes(tag)))
      .slice(0, 3);
  }, [cards, result]);

  const onPaste = (event) => {
    const image = [...(event.clipboardData?.items || [])].find((item) => item.type.startsWith("image/"));
    if (image) { event.preventDefault(); readImage(image.getAsFile()); }
  };
  const acceptFile = (file) => { if (file) readImage(file); };
  const chooseCode = (code) => {
    stopCamera();
    setSearchHint("");
    setError("");
    setTextError("");
    setResult({ payload: { type: "manual", status: code === "0000" ? "missing-mcc" : "parsed", mcc: code }, record: getMccByCode(code) });
  };
  const searchMcc = (event) => {
    event.preventDefault();
    const raw = query.trim();
    if (/^\d{4}$/.test(raw)) return chooseCode(raw);
    if (!raw) return setSearchHint("Enter a four-digit code or a category such as grocery.");
    if (matches.length === 1) return chooseCode(matches[0].code);
    if (matches.length > 1) {
      setSearchHint("Choose a matching category below.");
      document.getElementById("mcc-matches")?.querySelector("button")?.focus();
    }
  };

  const current = result?.payload;
  const badge = current?.status === "dynamic" ? "Dynamic gateway QR" : current?.status === "missing-mcc" ? "MCC not encoded (0000 / missing)" : result?.record?.riskLabel || "MCC not in this reference list";
  const badgeStyle = result?.record?.risk === "standard" ? { background: "#e8f1fd", color: "#0862d0" } : { background: "#fff2df", color: "#85520a" };

  return <div className={embedded ? "ciq-shell pb-4" : "ciq-shell min-h-screen pb-12"} onPaste={onPaste}>
    {!embedded && <header className="ciq-container ciq-container--wide flex items-center justify-between py-5"><Logo size="md" /><Link to="/" className="rounded-full border bg-white px-3 py-2 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)" }}><ArrowLeft className="mr-1 inline h-4 w-4" /> Home</Link></header>}
    {!embedded && <CustomerNav />}
    <main className="ciq-container max-w-4xl">
      {!embedded && <section className="pt-5 text-center"><span className="mx-auto grid h-12 w-12 place-items-center rounded-2xl text-white" style={{ background: "var(--ciq-teal-600)" }}><QrCode className="h-6 w-6" /></span>
        <p className="mt-4 text-xs font-bold uppercase tracking-wider" style={{ color: "var(--ciq-teal)" }}>On-device QR reader and merchant lookup</p>
        <h1 className="mt-2 font-display text-3xl font-extrabold">Indian MCC &amp; QR Code Checker</h1>
        <p className="mx-auto mt-2 max-w-2xl text-sm leading-relaxed" style={{ color: "var(--ciq-ink-soft)" }}>Read a static UPI or BharatQR merchant category code, or look up a merchant category by code or keyword.</p>
      </section>}

      {!embedded && <aside className="mt-6 flex gap-3 rounded-2xl border p-4" style={{ borderColor: "#e5e8ef", background: "#f3f5f9" }}><ShieldCheck className="mt-0.5 h-5 w-5 shrink-0" style={{ color: "#0862d0" }} /><p className="text-sm"><strong>100% Private:</strong> QR images and camera frames are decoded locally in your browser. Nothing is uploaded to any server.</p></aside>}

      <section className={`${embedded ? "mt-1" : "mt-5"} grid gap-4 lg:grid-cols-2`}>
        <article className="rounded-3xl border bg-white p-5" style={{ borderColor: "var(--ciq-line)" }}>
          <h2 className="font-display text-lg font-extrabold">Scan or upload a QR image</h2>
          <p className="mt-1 text-sm" style={{ color: "var(--ciq-ink-soft)" }}>Drop an image, choose a file, or paste a QR screenshot while this page is open.</p>
          <label onDragOver={(event) => { event.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)} onDrop={(event) => { event.preventDefault(); setDragging(false); acceptFile(event.dataTransfer.files?.[0]); }} className="mt-4 flex min-h-36 cursor-pointer focus-within:ring-2 flex-col items-center justify-center rounded-2xl border-2 border-dashed p-4 text-center" style={{ borderColor: dragging ? "var(--ciq-teal)" : "var(--ciq-line)", background: dragging ? "#e8f1fd" : "#f3f5f9" }}>
            <Upload className="h-6 w-6" style={{ color: "var(--ciq-teal)" }} /><span className="mt-2 text-sm font-semibold">Drag and drop or browse for an image</span><span className="mt-1 text-xs" style={{ color: "var(--ciq-ink-soft)" }}>PNG, JPG, WebP · decoded on this device</span>
            <input aria-label="Upload QR image" className="sr-only" type="file" accept="image/png,image/jpeg,image/webp,image/*" onChange={(event) => { acceptFile(event.target.files?.[0]); event.target.value = ""; }} />
          </label>
          <div className="mt-4 overflow-hidden rounded-2xl border" style={{ borderColor: "var(--ciq-line)" }}>
            <video ref={videoRef} aria-label="Live QR camera preview" autoPlay muted playsInline className={cameraOn ? "block max-h-72 w-full object-cover" : "hidden"} />
            <canvas ref={scanCanvas} className="hidden" aria-hidden="true" />
            <div className="flex gap-2 p-3">{cameraOn ? <button type="button" onClick={stopCamera} className="inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-semibold"><CameraOff className="h-4 w-4" /> Stop camera</button> : <button type="button" disabled={starting} onClick={startCamera} className="inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-semibold" style={{ borderColor: "var(--ciq-line)" }}><Camera className="h-4 w-4" /> {starting ? "Starting camera…" : "Start live camera scan"}</button>}</div>
          </div>
          {cameraError && <p role="status" className="mt-2 text-sm" style={{ color: "#85520a" }}>{cameraError}</p>}
          {error && <p role="alert" className="mt-2 text-sm" style={{ color: "#a63e38" }}>{error}</p>}
        </article>

        <article className="rounded-3xl border bg-white p-5" style={{ borderColor: "var(--ciq-line)" }}>
          <h2 className="font-display text-lg font-extrabold">Paste QR text or search MCC</h2>
          <form onSubmit={(event) => { event.preventDefault(); applyPayload(payloadText); }} className="mt-3">
            <label className="block text-xs font-semibold">Raw UPI URI or BharatQR payload<textarea aria-label="Paste raw QR text" value={payloadText} aria-invalid={!!textError} aria-describedby={textError ? "qr-text-error" : undefined} onChange={(event) => { setPayloadText(event.target.value); setResult(null); setTextError(""); }} rows="4" placeholder="upi://pay?pa=merchant@bank&pn=Merchant&mc=5411" className="mt-1 w-full rounded-xl border p-3 text-sm outline-none focus:ring-2" style={{ borderColor: "var(--ciq-line)" }} /></label>
            {textError && <p role="alert" id="qr-text-error" className="mt-2 text-sm" style={{ color: "#a63e38" }}>{textError}</p>}
            <button className="ciq-primary-gradient mt-2 w-full rounded-xl py-2.5 text-sm font-semibold text-white">Read QR text</button>
          </form>
          <form onSubmit={searchMcc} className="mt-5">
            <label htmlFor="mcc-search" className="block text-xs font-semibold">Search by four-digit MCC or category / merchant keyword</label>
            <div className="mt-1 flex rounded-xl border px-3" style={{ borderColor: "var(--ciq-line)" }}><Search className="mt-3 h-4 w-4 shrink-0" /><input id="mcc-search" type="search" aria-label="Search MCC codes" value={query} onChange={(event) => { setQuery(event.target.value); setSearchHint(""); setResult(null); }} placeholder="grocery, rent, utility, IRCTC, fuel" className="w-full px-2 py-2.5 text-sm outline-none" /></div>
            <button type="submit" className="mt-2 rounded-xl border px-3 py-2 text-sm font-semibold">Look up MCC</button>
          </form>
          {(query.trim() || searchHint) && <p role="status" className="mt-2 text-sm">{searchHint || (matches.length
            ? `${matches.length} matching ${matches.length === 1 ? "category" : "categories"}`
            : "No category found. Try another keyword or a four-digit code.")}</p>}
          <div id="mcc-matches" role="group" className="mt-3 max-h-48 space-y-1 overflow-y-auto" aria-label="MCC search results">{matches.map((item) => <button key={item.code} type="button" onClick={() => chooseCode(item.code)} className="flex min-h-11 w-full flex-wrap items-center justify-between gap-2 rounded-lg px-2 py-2 text-left text-sm hover:bg-[#f3f5f9]"><span><strong>{item.code}</strong> · {item.name}</span><span className="shrink-0" style={{ color: "var(--ciq-ink-soft)" }}>{item.bucket}</span></button>)}</div>
        </article>
      </section>

      {result && <section ref={resultRef} tabIndex={-1} aria-label="Lookup result" className="mt-5 scroll-mt-5 rounded-3xl border bg-white p-5 [overflow-wrap:anywhere]" style={{ borderColor: "var(--ciq-line)" }}>
        <div className="flex flex-wrap items-start justify-between gap-3"><div><p className="text-xs font-bold uppercase tracking-wide" style={{ color: "var(--ciq-ink-soft)" }}>Lookup result</p><h2 className="mt-1 font-display text-2xl font-extrabold">{current?.mcc || "MCC unavailable"}{result.record ? ` · ${result.record.name}` : current?.status === "dynamic" ? " · Dynamic gateway QR" : ""}</h2></div><span className="rounded-full px-3 py-1.5 text-xs font-bold" style={badgeStyle}>{badge}</span></div>
        {current?.status === "dynamic" && <p className="mt-3 rounded-xl p-3 text-sm" style={{ background: "#fff7e8" }}>Dynamic Gateway QR — MCC is assigned at checkout by the payment gateway and cannot be read from the static QR image.</p>}
        {current?.status === "missing-mcc" && <p className="mt-3 rounded-xl p-3 text-sm" style={{ background: "#fff7e8" }}>This QR does not encode a usable merchant MCC. Personal P2P QRs or some aggregator QRs may omit MCC; RuPay credit card payments or reward accrual may not be supported. Confirm with the payment app and issuer.</p>}
        {result.record && <><p className="mt-3 text-sm"><strong>Official MCC category:</strong> {result.record.name} · <strong>Spend bucket:</strong> {result.record.bucket} · <strong>Merchant / city:</strong> {current?.payeeName || current?.merchant || "Not encoded"}{current?.city ? `, ${current.city}` : ""}</p>
          {current?.type === "upi" && <p className="mt-1 text-sm"><strong>Payee VPA:</strong> {current.payeeVpa || "Not encoded"}{current.amount && <> · <strong>Amount:</strong> ₹{current.amount}</>}{current.orgid && <> · <strong>Org ID:</strong> {current.orgid}</>}</p>}
          <p className="mt-3 text-xs leading-relaxed" style={{ color: "var(--ciq-ink-soft)" }}>A category match is not a promise of rewards. Each issuer and card applies its own reward rate, caps, MCC exclusions, network routing and fee rules. Confirm the specific card’s current MITC.</p>
          {result.record.risk !== "standard" && <p className="mt-2 text-sm"><strong>Watchout:</strong> This category is commonly excluded or can attract a surcharge / fee treatment. Check the issuer’s current terms and merchant checkout screen.</p>}
          {recommendations.length > 0 ? <div className="mt-4"><h3 className="font-display font-bold">Cards to review for this spend type</h3><ul className="mt-2 grid gap-2 sm:grid-cols-3">{recommendations.map((card) => {
            const watchouts = [...(card.exclusions || []), ...(card.highlights || [])].filter((line) => /mcc|exclu|fuel|rent|wallet|utilit|government|education|insurance|cap|surcharge|2026|2027/i.test(line)).slice(0, 2);
            return <li key={card.id} className="rounded-xl border p-3 text-sm" style={{ borderColor: "var(--ciq-line)" }}><a className="font-semibold" target="_top" href={`${BASE}/cards/${encodeURIComponent(card.id)}/`}>{card.name}</a><p className="mt-1 text-xs">{card.rewardLine}</p>{watchouts.length > 0 && <p className="mt-1 text-xs" style={{ color: "var(--ciq-ink-soft)" }}>Issuer watchouts: {watchouts.join("; ")}</p>}<p className="mt-2 text-xs"><a target="_top" href={`${BASE}/compare/`}>Compare cards</a> · <a target="_top" href={`${BASE}/calculator/`}>Estimate value</a></p></li>;
          })}</ul></div> : <p className="mt-3 text-xs"><a target="_top" href={`${BASE}/compare/`}>Compare cards</a> · <a target="_top" href={`${BASE}/calculator/`}>Estimate value</a></p>}
        </>}
        {current?.amount && !(result.record && current?.type === "upi") && <p className="mt-2 text-sm"><strong>Encoded amount:</strong> ₹{current.amount}</p>}
      </section>}

      {!embedded && <section className="mt-5 rounded-2xl border p-4 text-sm leading-relaxed" style={{ borderColor: "var(--ciq-line)", background: "rgba(255,255,255,.7)" }}><h2 className="font-display font-extrabold">Accuracy and card terms</h2><p className="mt-1">Static UPI and BharatQR payloads can encode the merchant’s registered MCC. Rare PSP routing or settlement differences may result in a different MCC reaching the card issuer. A displayed category is indicative; it cannot confirm final reward eligibility or surcharge. Category labels follow network MCC references such as the <a target="_top" href="https://usa.visa.com/content/dam/VCOM/download/merchants/visa-merchant-data-standards-manual.pdf">Visa Merchant Data Standards Manual</a>.</p><p className="mt-2"><a target="_top" href={`${PUBLIC_ORIGIN}/methodology/`}>How we research card terms</a> · <a target="_top" href={`${PUBLIC_ORIGIN}/calculator/`}>Estimate card value after fees</a> · <a target="_top" href={`${PUBLIC_ORIGIN}/reward-calculator/`}>Compare reward points and transfer values</a> · <a target="_top" href={`${PUBLIC_ORIGIN}/lounge-checker/`}>Check lounge spend eligibility</a> · <a target="_top" href={`${PUBLIC_ORIGIN}/compare/`}>Compare cards side by side</a></p></section>}
    </main>
  </div>;
}
