import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Camera, CameraOff, Search, Upload, QrCode } from "lucide-react";
import { getMccByCode, searchMccCodes } from "../data/indianMccCodes";
import { searchBrandMccs } from "../data/indianBrandMccs";
import { decodeQrImage, getQrDecoder, parseQrMccPayload } from "../utils/qrMccParser";
import SiteHeader from "./SiteHeader";

const PUBLIC_ORIGIN = "https://findmybest.cards";
const BASE = process.env.PUBLIC_URL || "";
const QUICK_CODES = [
  ["5411", "Grocery"],
  ["5541", "Fuel"],
  ["6540", "Wallet"],
  ["6513", "Rent"],
  ["4900", "Utilities"],
  ["8211", "Education"],
];
const categoryTags = {
  Grocery: ["grocery", "shopping"], Dining: ["dining", "food", "shopping"], Travel: ["travel", "lounge", "forex"],
  Telecom: ["utility", "online"], Electronics: ["shopping", "online"], Retail: ["shopping", "online"],
  Fuel: ["fuel"], Utilities: ["utility"], Rent: ["utility"], Education: ["education"], Medical: ["medical"],
  Transport: ["travel"], Insurance: ["insurance", "utility"],
};

function cleanWatchoutText(lines) {
  const cleaned = lines
    .filter((line) => /mcc|exclu|fuel|rent|wallet|utilit|government|education|insurance|cap|surcharge|2026|2027/i.test(line))
    .map((line) => line.replace(/\.;/g, ".").replace(/;\s*$/g, "").replace(/\s+/g, " ").trim())
    .filter(Boolean);
  if (!cleaned.length) return "";
  const first = cleaned[0];
  return first.length > 120 ? `${first.slice(0, 117).replace(/\s+\S*$/, "")}…` : first;
}

export default function MccChecker() {
  const embedded = typeof window !== "undefined" && new URLSearchParams(window.location.hash.split("?")[1] || "").get("embedded") === "1";
  const [activeTab, setActiveTab] = useState("scan");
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
      setTextError(parsed.status === "empty" ? "Paste QR text before reading it." : "This text doesn’t look like a UPI or BharatQR code. To check a four-digit MCC, use Search MCC.");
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
    setActiveTab("scan");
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
      setCameraError("Camera scanning is unavailable in this browser. Upload a QR image or paste its text instead.");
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
        ? "Camera permission was denied. You can still upload an image or paste QR text; nothing leaves this device."
        : "Could not start the camera. Check browser permissions and use HTTPS, or choose an image instead.");
    } finally {
      setStarting(false);
    }
  };

  const switchTab = (tab) => {
    if (tab !== "scan" && cameraOn) stopCamera();
    setActiveTab(tab);
  };

  const matches = useMemo(() => query.trim() ? searchMccCodes(query, 1000) : [], [query]);
  const brandMatches = useMemo(() => query.trim() ? searchBrandMccs(query, 8) : [], [query]);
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
  const badge = current?.status === "dynamic" ? "Dynamic gateway QR" : current?.status === "missing-mcc" ? "MCC missing (0000)" : result?.record?.riskLabel || "Not in reference list";
  const badgeStyle = result?.record?.risk === "standard" ? { background: "#e8f1fd", color: "#0862d0" } : { background: "#fff3dc", color: "#8a5200" };
  const metaParts = [];
  if (result?.record?.bucket) metaParts.push(result.record.bucket);
  if (current?.payeeName || current?.merchant) metaParts.push(current.payeeName || current.merchant);
  if (current?.city) metaParts.push(current.city);
  if (current?.type === "upi" && current.payeeVpa) metaParts.push(`VPA ${current.payeeVpa}`);
  if (current?.amount) metaParts.push(`₹${current.amount}`);
  if (current?.orgid) metaParts.push(`Org ${current.orgid}`);

  const tabs = [
    ["scan", "Scan / Upload QR", "Scan QR"],
    ["search", "Search MCC", "Search MCC"],
    ["paste", "Paste QR Text", "Paste QR"],
  ];

  return <div className={embedded ? "bg-transparent pb-2" : "ciq-shell min-h-screen pb-14"} onPaste={onPaste}>
    {!embedded && <SiteHeader />}
    <main className={embedded ? "w-full max-w-none px-0 py-0" : "mx-auto w-full max-w-[980px] px-4 sm:px-6"}>
      {!embedded && <section className="pt-8 pb-5 text-center">
        <span className="mx-auto grid h-11 w-11 place-items-center rounded-2xl text-white" style={{ background: "#0862d0" }}><QrCode className="h-5 w-5" /></span>
        <h1 className="mt-4 font-display text-3xl sm:text-4xl font-bold tracking-tight" style={{ color: "#111318" }}>Indian MCC &amp; QR Code Checker</h1>
        <p className="mx-auto mt-2 max-w-xl text-base" style={{ color: "#626873" }}>Scan a static UPI or BharatQR code, or look up any merchant category code.</p>
        <p className="mt-2 text-xs font-medium" style={{ color: "#626873" }}>100% on-device · Nothing is uploaded to any server</p>
      </section>}

      <section className={`${embedded ? "mt-0" : "mt-2"} rounded-3xl border bg-white p-5 sm:p-7`} style={{ borderColor: "#e5e8ef", boxShadow: "0 2px 14px -8px rgba(17,19,24,0.08)" }}>
        <div role="tablist" aria-label="Lookup method" className="mx-auto grid w-full max-w-md grid-cols-3 rounded-full p-1" style={{ background: "#f3f5f9" }}>
          {tabs.map(([id, label, mobileLabel]) => {
            const selected = activeTab === id;
            return <button
              key={id}
              type="button"
              role="tab"
              aria-selected={selected}
              aria-controls={`mcc-panel-${id}`}
              id={`mcc-tab-${id}`}
              onClick={() => switchTab(id)}
              className="min-w-0 min-h-10 rounded-full px-2 sm:px-3 py-2 text-xs sm:text-sm font-semibold transition-all whitespace-nowrap"
              style={selected ? { background: "#fff", color: "#111318", boxShadow: "0 1px 4px rgba(17,19,24,0.10)" } : { color: "#626873" }}
            ><span className="sm:hidden">{mobileLabel}</span><span className="hidden sm:inline">{label}</span></button>;
          })}
        </div>

        {/* Panel 1: Scan / Upload QR (primary) */}
        <div id="mcc-panel-scan" role="tabpanel" aria-labelledby="mcc-tab-scan" hidden={activeTab !== "scan"} className="mt-6">
          <div
            onDragOver={(event) => { event.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => { event.preventDefault(); setDragging(false); acceptFile(event.dataTransfer.files?.[0]); }}
            className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed px-5 py-7 sm:py-8 text-center transition-colors"
            style={{ borderColor: dragging ? "#0862d0" : "#d5dbe6", background: dragging ? "#e8f1fd" : "#f3f5f9" }}
          >
            <video ref={videoRef} aria-label="Live QR camera preview" autoPlay muted playsInline className={cameraOn ? "mb-5 block max-h-72 w-full max-w-md rounded-2xl bg-black object-cover" : "hidden"} />
            {!cameraOn && (
              <>
                <span className="grid h-12 w-12 place-items-center rounded-2xl bg-white" style={{ color: "#0862d0", boxShadow: "0 2px 8px -2px rgba(17,19,24,0.10)" }}><QrCode className="h-6 w-6" /></span>
                <p className="mt-3.5 text-base font-semibold tracking-tight" style={{ color: "#111318" }}>Check a merchant’s QR before you pay</p>
                <p className="mt-1 max-w-md text-xs sm:text-sm" style={{ color: "#626873" }}>See the MCC and typical card reward treatment on static UPI &amp; BharatQR codes.</p>
              </>
            )}
            <canvas ref={scanCanvas} className="hidden" aria-hidden="true" />
            <div className="mt-5 flex w-full max-w-xs sm:max-w-none flex-col sm:flex-row items-stretch sm:items-center justify-center gap-2.5">
              {cameraOn
                ? <button type="button" onClick={stopCamera} className="inline-flex min-h-12 items-center justify-center gap-2 rounded-full border bg-white px-6 py-2.5 text-sm font-semibold whitespace-nowrap" style={{ borderColor: "#d5dbe6", color: "#111318" }}><CameraOff className="h-4 w-4" /> Stop camera</button>
                : <button type="button" disabled={starting} onClick={startCamera} className="ciq-primary-gradient inline-flex min-h-12 items-center justify-center gap-2 rounded-full px-6 py-2.5 text-sm font-semibold text-white whitespace-nowrap"><Camera className="h-4 w-4" /> {starting ? "Starting camera…" : "Scan QR with camera"}</button>}
              <label className="inline-flex min-h-12 cursor-pointer items-center justify-center gap-2 rounded-full border bg-white px-6 py-2.5 text-sm font-semibold whitespace-nowrap transition-colors hover:border-[#0862d0] hover:text-[#0862d0] focus-within:ring-2" style={{ borderColor: "#d5dbe6", color: "#111318" }}>
                <Upload className="h-4 w-4" /> Upload QR image
                <input aria-label="Upload QR image" className="sr-only" type="file" accept="image/png,image/jpeg,image/webp,image/*" onChange={(event) => { acceptFile(event.target.files?.[0]); event.target.value = ""; }} />
              </label>
            </div>
            <p className="mt-3.5 text-xs" style={{ color: "#626873" }}>Or drop an image here · press Ctrl+V to paste · PNG, JPG, WebP</p>
          </div>
          {cameraError && <p role="status" className="mt-3 text-center text-sm" style={{ color: "#8a5200" }}>{cameraError}</p>}
          {error && <p role="alert" className="mt-3 text-center text-sm" style={{ color: "#a63e38" }}>{error}</p>}
        </div>

        {/* Panel 2: Search MCC */}
        <div id="mcc-panel-search" role="tabpanel" aria-labelledby="mcc-tab-search" hidden={activeTab !== "search"} className="mt-6">
          <form onSubmit={searchMcc}>
            <label htmlFor="mcc-search" className="block text-xs font-semibold mb-2" style={{ color: "#626873" }}>Four-digit MCC or keyword (e.g. grocery, fuel, rent, wallet)</label>
            <div className="flex flex-col sm:flex-row gap-2.5">
              <div className="flex flex-1 min-h-12 items-center gap-2.5 rounded-2xl border px-4" style={{ background: "#f3f5f9", borderColor: "#e5e8ef" }}>
                <Search className="h-4 w-4 shrink-0" style={{ color: "#626873" }} />
                <input
                  id="mcc-search"
                  type="search"
                  aria-label="Search MCC codes"
                  value={query}
                  onChange={(event) => { setQuery(event.target.value); setSearchHint(""); setResult(null); }}
                  placeholder="Try 5411, Swiggy, IOCL, kirana, bijli, rent…"
                  className="w-full min-w-0 bg-transparent py-2.5 text-base outline-none"
                  style={{ color: "#111318" }}
                />
              </div>
              <button type="submit" className="ciq-primary-gradient min-h-12 shrink-0 rounded-full px-6 text-sm font-semibold text-white">Look up</button>
            </div>
          </form>

          {!query.trim() && !result && (
            <div className="mt-4 flex flex-wrap items-center gap-2">
              <span className="text-xs font-medium" style={{ color: "#626873" }}>Common:</span>
              {QUICK_CODES.map(([code, label]) => (
                <button
                  key={code}
                  type="button"
                  onClick={() => { setQuery(code); chooseCode(code); }}
                  className="min-h-9 rounded-full border bg-white px-3 py-1.5 text-xs font-semibold transition-colors hover:border-[#0862d0] hover:text-[#0862d0]"
                  style={{ borderColor: "#e5e8ef", color: "#111318" }}
                ><span className="font-mono">{code}</span> · {label}</button>
              ))}
            </div>
          )}

          {(query.trim() || searchHint) && <p role="status" className="mt-3 text-sm" style={{ color: "#626873" }}>{searchHint || (matches.length
            ? `${matches.length} matching ${matches.length === 1 ? "category" : "categories"}`
            : brandMatches.length
              ? `${brandMatches.length} indicative brand ${brandMatches.length === 1 ? "match" : "matches"} below`
              : "No category found. Try another keyword or a four-digit code.")}</p>}

          {brandMatches.length > 0 && (
            <div aria-label="Indicative brand MCC matches" className="mt-3 rounded-2xl border p-3.5" style={{ background: "#f3f5f9", borderColor: "#e5e8ef" }}>
              <p className="text-xs font-semibold" style={{ color: "#4f5662" }}>Indicative brand / app MCCs <span className="font-normal">— verify live QR before paying</span></p>
              <div className="mt-2 flex flex-wrap gap-2">
                {brandMatches.map((brand) => (
                  <button
                    key={brand.name}
                    type="button"
                    onClick={() => chooseCode(brand.codes[0])}
                    className="min-h-10 rounded-full border bg-white px-3.5 py-1.5 text-left text-xs font-semibold transition-colors hover:border-[#0862d0] hover:text-[#0862d0]"
                    style={{ borderColor: "#d5dbe6", color: "#111318" }}
                  >{brand.name} · <span className="font-mono">{brand.codes.join(" / ")}</span></button>
                ))}
              </div>
            </div>
          )}

          {matches.length > 0 && !(result?.payload?.type === "manual" && result.payload.mcc && matches.length === 1) && (
            <div id="mcc-matches" role="group" className="mt-3 flex flex-wrap gap-2" aria-label="MCC search results">
              {matches.slice(0, 12).map((item) => {
                const isSelected = result?.payload?.mcc === item.code;
                return <button
                  key={item.code}
                  type="button"
                  onClick={() => chooseCode(item.code)}
                  className="min-h-11 rounded-full border px-3.5 py-2 text-left text-sm transition-colors"
                  style={isSelected
                    ? { background: "#e8f1fd", borderColor: "#9ec2ee", color: "#0862d0" }
                    : { background: "#f3f5f9", borderColor: "transparent", color: "#111318" }}
                ><span className="font-mono font-semibold">{item.code}</span> · {item.name}</button>;
              })}
            </div>
          )}
        </div>

        {/* Panel 3: Paste QR Text */}
        <div id="mcc-panel-paste" role="tabpanel" aria-labelledby="mcc-tab-paste" hidden={activeTab !== "paste"} className="mt-6">
          <form onSubmit={(event) => { event.preventDefault(); applyPayload(payloadText); }}>
            <label htmlFor="qr-payload-input" className="block text-xs font-semibold mb-2" style={{ color: "#626873" }}>Raw UPI URI or BharatQR payload</label>
            <textarea
              id="qr-payload-input"
              aria-label="Paste raw QR text"
              value={payloadText}
              aria-invalid={!!textError}
              aria-describedby={textError ? "qr-text-error" : undefined}
              onChange={(event) => { setPayloadText(event.target.value); setResult(null); setTextError(""); }}
              rows="3"
              placeholder="upi://pay?pa=merchant@bank&pn=Merchant&mc=5411"
              className="w-full resize-none rounded-2xl border p-4 text-sm outline-none focus:ring-2"
              style={{ background: "#f3f5f9", borderColor: "#e5e8ef", color: "#111318" }}
            />
            {textError && <p role="alert" id="qr-text-error" className="mt-2 text-sm" style={{ color: "#a63e38" }}>{textError}</p>}
            <div className="mt-3 flex justify-end">
              <button type="submit" className="ciq-primary-gradient min-h-11 rounded-full px-6 text-sm font-semibold text-white">Read QR text</button>
            </div>
          </form>
        </div>

        <p className="mt-5 pt-4 border-t text-center text-xs" style={{ borderColor: "#eef1f6", color: "#626873" }}>
          Decoded locally in your browser · No QR image, camera frame, or payload leaves this device.
        </p>
      </section>

      {result && <section ref={resultRef} tabIndex={-1} aria-label="Lookup result" className="mt-4 scroll-mt-5 rounded-3xl border bg-white p-5 sm:p-7 [overflow-wrap:anywhere]" style={{ borderColor: "#e5e8ef", boxShadow: "0 2px 14px -8px rgba(17,19,24,0.08)" }}>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="min-w-0">
            <h2 className="font-display text-xl sm:text-2xl font-bold tracking-tight flex flex-wrap items-center gap-2.5" style={{ color: "#111318" }}>
              <span className="inline-flex items-center rounded-lg px-2.5 py-0.5 font-mono text-base font-bold" style={{ background: "#f3f5f9", color: "#111318" }}>{current?.mcc || "—"}</span>
              <span>{result.record ? result.record.name : current?.status === "dynamic" ? "Dynamic gateway QR" : "MCC unavailable"}</span>
            </h2>
            {metaParts.length > 0 && <p className="mt-1.5 text-sm" style={{ color: "#626873" }}>{metaParts.join(" · ")}</p>}
          </div>
          <span className="shrink-0 rounded-full px-3 py-1.5 text-xs font-semibold" style={badgeStyle}>{badge}</span>
        </div>

        {current?.status === "dynamic" && <p className="mt-4 rounded-2xl p-3.5 text-sm" style={{ background: "#fff8eb", color: "#6b4100" }}>Dynamic gateway QR — MCC is assigned at checkout by the payment gateway and cannot be read from the static QR image.</p>}
        {current?.status === "missing-mcc" && <p className="mt-4 rounded-2xl p-3.5 text-sm" style={{ background: "#fff8eb", color: "#6b4100" }}>This QR omits a usable merchant MCC. Personal P2P or aggregator QRs may not support RuPay credit card payments or earn rewards.</p>}

        {result.record && <>
          {result.record.risk !== "standard" && <p className="mt-4 rounded-2xl p-3.5 text-sm" style={{ background: "#fff8eb", color: "#6b4100" }}><strong>Watchout:</strong> Commonly excluded from rewards or subject to surcharges. Check your card’s MITC before paying.</p>}
          {recommendations.length > 0 ? <div className="mt-5">
            <h3 className="text-xs font-semibold uppercase tracking-wide" style={{ color: "#626873" }}>Cards to review for {result.record.bucket.toLowerCase()}</h3>
            <ul className="mt-2.5 grid gap-3 sm:grid-cols-3">
              {recommendations.map((card) => {
                const watchout = cleanWatchoutText([...(card.exclusions || []), ...(card.highlights || [])]);
                return <li key={card.id} className="flex flex-col rounded-2xl border p-4 text-sm" style={{ borderColor: "#e5e8ef", background: "#fafbfd" }}>
                  <a className="font-semibold hover:underline" style={{ color: "#111318" }} target="_top" href={`${BASE}/cards/${encodeURIComponent(card.id)}/`}>{card.name}</a>
                  <p className="mt-1 text-xs" style={{ color: "#4f5662" }}>{card.rewardLine}</p>
                  {watchout && <p className="mt-2 text-xs line-clamp-2" style={{ color: "#626873" }}>{watchout}</p>}
                  <p className="mt-auto pt-3 text-xs font-medium flex gap-3">
                    <a target="_top" style={{ color: "#0862d0" }} href={`${BASE}/compare/`}>Compare ›</a>
                    <a target="_top" style={{ color: "#0862d0" }} href={`${BASE}/calculator/`}>Value ›</a>
                  </p>
                </li>;
              })}
            </ul>
          </div> : <p className="mt-4 text-sm font-medium flex flex-wrap gap-4">
            <a target="_top" style={{ color: "#0862d0" }} href={`${BASE}/compare/`}>Compare cards ›</a>
            <a target="_top" style={{ color: "#0862d0" }} href={`${BASE}/calculator/`}>Estimate annual value ›</a>
          </p>}
          <p className="mt-4 text-xs leading-relaxed" style={{ color: "#626873" }}>Category matches are indicative — final rewards, caps, exclusions and surcharges depend on issuer terms and settlement routing.</p>
        </>}
      </section>}

      {!embedded && <section className="mt-5 rounded-3xl border bg-white p-5 sm:p-6 text-sm leading-relaxed" style={{ borderColor: "#e5e8ef" }}>
        <h2 className="font-display font-bold text-base" style={{ color: "#111318" }}>Accuracy &amp; card terms</h2>
        <p className="mt-1.5" style={{ color: "#4f5662" }}>Static UPI and BharatQR payloads can encode the merchant’s registered MCC. Network routing may occasionally differ at settlement. Labels follow references such as the <a target="_top" style={{ color: "#0862d0" }} href="https://usa.visa.com/content/dam/VCOM/download/merchants/visa-merchant-data-standards-manual.pdf">Visa Merchant Data Standards Manual</a>.</p>
        <p className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs font-medium">
          <a target="_top" style={{ color: "#0862d0" }} href={`${PUBLIC_ORIGIN}/methodology/`}>Methodology ›</a>
          <a target="_top" style={{ color: "#0862d0" }} href={`${PUBLIC_ORIGIN}/calculator/`}>Value calculator ›</a>
          <a target="_top" style={{ color: "#0862d0" }} href={`${PUBLIC_ORIGIN}/compare/`}>Compare cards ›</a>
        </p>
      </section>}
    </main>
  </div>;
}
