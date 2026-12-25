import { getMccByCode } from "../data/indianMccCodes";

export const WALLET_STORAGE_KEY = "findmybest.wallet-picker.v1";
export const GST_RATE = 0.18;
export const POINT_VALUE_INR = 0.25;

export const SPEND_SCENARIOS = [
  { id: "online", label: "Online shopping", tags: ["online", "shopping"], terms: ["online", "shopping", "e-commerce", "ecommerce"] },
  { id: "upi", label: "UPI / QR", tags: ["upi", "online"], terms: ["upi", "qr", "wallet", "merchant"] },
  { id: "dining", label: "Groceries & dining", tags: ["grocery", "dining", "food"], terms: ["grocery", "groceries", "dining", "restaurant", "food"] },
  { id: "travel", label: "Flights & hotels", tags: ["travel", "lounge", "forex"], terms: ["travel", "flight", "airline", "hotel", "lounge"] },
  { id: "utility", label: "Utilities & rent", tags: ["utility", "rent"], terms: ["utility", "utilities", "electricity", "rent", "bill"] },
  { id: "fuel", label: "Fuel", tags: ["fuel"], terms: ["fuel", "petrol", "diesel"] },
  { id: "other", label: "General spend", tags: [], terms: ["general", "other", "retail"] },
];

const CATEGORY_TAGS = {
  Grocery: ["grocery", "dining"], Dining: ["dining", "food"], Travel: ["travel"],
  Utilities: ["utility"], Rent: ["rent"], Fuel: ["fuel"], Telecom: ["utility"],
  Transport: ["travel"], Medical: ["medical"], Retail: ["shopping", "online"],
  Electronics: ["shopping", "online"],
};

const asAmount = (value) => {
  const amount = Number(value || 0);
  return Number.isFinite(amount) && amount >= 0 ? Math.min(amount, 100_000_000) : 0;
};

function scenarioFor(value) {
  const text = String(value || "other").trim().toLowerCase();
  if (/^\d{4}$/.test(text)) {
    const record = getMccByCode(text);
    if (!record) return { id: text, label: `MCC ${text}`, tags: [], terms: [text], unknownMcc: true };
    const tags = CATEGORY_TAGS[record.bucket] || [];
    return { id: text, label: `${text} · ${record.name}`, tags, terms: [text, ...(record.keywords || "").toLowerCase().split(/\s+/), ...record.name.toLowerCase().split(/\s+/)], mcc: text };
  }
  return SPEND_SCENARIOS.find((item) => item.id === text) || SPEND_SCENARIOS.find((item) => item.id === "other");
}

function amountFromText(text) {
  const match = String(text || "").match(/₹\s*([\d,.]+)\s*(lakh|lac|k)?/i);
  if (!match) return null;
  const number = Number(match[1].replace(/,/g, ""));
  if (!Number.isFinite(number)) return null;
  const unit = (match[2] || "").toLowerCase();
  return number * (unit === "lakh" || unit === "lac" ? 100_000 : unit === "k" ? 1_000 : 1);
}

function feeWaiverThreshold(card) {
  const text = [card.annualFee, ...(card.highlights || []), ...(card.exclusions || [])].join(" ");
  const match = text.match(/(?:waiv\w*|revers\w*|fee\s+free)[^₹.]{0,70}(₹\s*[\d,.]+\s*(?:lakh|lac|k)?)/i);
  return match ? amountFromText(match[1]) : null;
}

function cashRate(card, scenario) {
  if (card.rewardCalculationNote) return null;
  const text = String(card.rewardLine || "").toLowerCase();
  const matches = [...text.matchAll(/(\d+(?:\.\d+)?)\s*%\s*([a-z &/-]{0,28})/g)];
  if (!matches.length) return null;
  let best = null;
  for (const match of matches) {
    const rate = Number(match[1]) / 100;
    const context = `${match[2]} ${text.slice(Math.max(0, match.index - 24), match.index)}`;
    const labelMatch = scenario.terms.some((term) => term.length > 2 && context.includes(term));
    const generic = !/(online|offline|dining|travel|fuel|grocery|utility|upi|shopping)/.test(context);
    const offlineRate = context.includes("offline") && !["online", "upi", "travel", "utility"].includes(scenario.id);
    if (labelMatch || generic || offlineRate) best = Math.max(best || 0, rate);
  }
  return best;
}

function pointsRate(card, scenario) {
  if (card.rewardCalculationNote) return null;
  const text = String(card.rewardLine || "").toLowerCase();
  const pattern = /(\d+(?:\.\d+)?)\s*(?:reward\s*)?points?\s*(?:per|\/)\s*₹?\s*100/g;
  const rates = [...text.matchAll(pattern)].map((match) => Number(match[1]));
  if (!rates.length) return null;
  const relevant = scenario.terms.some((term) => term.length > 2 && text.includes(term)) || scenario.id === "other";
  return relevant ? Math.max(...rates) * POINT_VALUE_INR / 100 : null;
}

function exclusionFor(card, scenario) {
  const explicitExclusions = (card.exclusions || []).join(" ").toLowerCase();
  const exclusionHighlights = (card.highlights || []).filter((line) => /exclude|no cashback|not earn|does not earn|not eligible/i.test(line)).join(" ").toLowerCase();
  const text = `${explicitExclusions} ${exclusionHighlights}`;
  const matched = scenario.terms.find((term) => term.length > 2 && text.includes(term));
  if (!matched && scenario.mcc && text.includes(scenario.mcc)) return `MCC ${scenario.mcc} appears in this card’s listed exclusions.`;
  if (!matched) return "";
  return `Card terms mention ${matched} among exclusions or watchouts; verify the issuer’s exact MCC rules.`;
}

function monthlyCap(card, scenario) {
  const lines = [...(card.highlights || []), ...(card.exclusions || [])].filter((line) => /cap|maximum|max\b|capped|statement cycle|per month|monthly/i.test(line));
  const capTerm = scenario.id === "online" ? "online" : ["dining", "fuel", "utility"].includes(scenario.id) ? "offline" : "";
  if (capTerm) {
    for (const line of lines) {
      const match = line.match(new RegExp(`${capTerm}[^₹]{0,55}₹\\s*([\\d,]+)`, "i"));
      if (match) return Number(match[1].replace(/,/g, ""));
    }
  }
  const amounts = lines.flatMap((line) => [...line.matchAll(/₹\s*([\d,]+)/gi)].map((match) => Number(match[1].replace(/,/g, ""))));
  return amounts.length ? Math.max(...amounts) : null;
}

function spendMilestoneLines(card, matcher) {
  return [...(card.highlights || []), ...(card.exclusions || [])].filter((line) => matcher.test(line));
}

function quarterThreshold(card) {
  const lines = spendMilestoneLines(card, /quarter|3 calendar months|preceding.{0,12}months/i);
  const amounts = lines.flatMap((line) => [...line.matchAll(/₹\s*([\d,.]+)\s*(lakh|lac|k)?/gi)].map((match) => amountFromText(match[0]))).filter(Number.isFinite);
  return amounts.length ? Math.min(...amounts) : null;
}

function bonusMilestones(card) {
  return spendMilestoneLines(card, /milestone|bonus tier|bonus on spends/i).flatMap((line) => {
    const threshold = amountFromText(line.match(/₹\s*[\d,.]+\s*(?:lakh|lac|k)?/i)?.[0]);
    return threshold == null ? [] : [{ threshold, text: line }];
  });
}

export function evaluateCardSpend(card, amount, scenarioValue, used = {}) {
  const scenario = scenarioFor(scenarioValue);
  const spend = asAmount(amount);
  const monthlySpendUsed = asAmount(used.monthlySpendUsed);
  const quarterlySpendUsed = asAmount(used.quarterlySpendUsed);
  const annualSpendUsed = asAmount(used.annualSpendUsed);
  const exclusion = exclusionFor(card, scenario);
  const tags = (card.bestFor || []).map((tag) => String(tag).toLowerCase());
  const matchesCategory = scenario.id === "other" || scenario.tags.some((tag) => tags.includes(tag)) || scenario.terms.some((term) => term.length > 2 && String(card.rewardLine || "").toLowerCase().includes(term));
  const rate = cashRate(card, scenario) ?? pointsRate(card, scenario) ?? 0;
  const excluded = Boolean(exclusion);
  const grossBeforeCap = excluded ? 0 : spend * rate;
  const cap = monthlyCap(card, scenario);
  const capRemaining = cap == null ? null : Math.max(0, cap - monthlySpendUsed * rate);
  const grossRewardValue = capRemaining == null ? grossBeforeCap : Math.min(grossBeforeCap, capRemaining);
  const capAlert = cap != null && grossBeforeCap > capRemaining;
  const annualThreshold = feeWaiverThreshold(card);
  const projectedAnnualSpend = annualSpendUsed + spend;
  const feeWaived = annualThreshold != null && projectedAnnualSpend >= annualThreshold;
  const quarterSpendThreshold = quarterThreshold(card);
  const projectedQuarterSpend = quarterlySpendUsed + spend;
  const reachedQuarterThreshold = quarterSpendThreshold != null && projectedQuarterSpend >= quarterSpendThreshold;
  const annualFee = feeWaived || card.lifetimeFree ? 0 : asAmount(card.annualFeeAmount) * (1 + GST_RATE);
  const netValue = grossRewardValue - annualFee;
  const alerts = [];
  if (excluded) alerts.push(exclusion);
  if (!matchesCategory && !excluded) alerts.push("This category is not listed as a core reward use; estimate uses only an explicitly stated general rate, if available.");
  if (capAlert) alerts.push(`Possible cap reached: about ₹${capRemaining.toFixed(0)} reward room remains this cycle, based on the spend entered.`);
  else if (cap != null) alerts.push(`Potential statement-cycle cap: ₹${cap.toLocaleString("en-IN")} (remaining estimate uses total spend entered this month).`);
  if (annualThreshold != null) alerts.push(`Annual fee-waiver progress: ₹${Math.min(projectedAnnualSpend, annualThreshold).toLocaleString("en-IN")} of ₹${annualThreshold.toLocaleString("en-IN")}${feeWaived ? " — threshold reached" : " — including this spend"}.`);
  if (quarterSpendThreshold != null) alerts.push(`Quarterly spend progress: ₹${Math.min(projectedQuarterSpend, quarterSpendThreshold).toLocaleString("en-IN")} of ₹${quarterSpendThreshold.toLocaleString("en-IN")}${reachedQuarterThreshold ? " — threshold reached" : " — including this spend"}; confirm the issuer’s eligible-spend window.`);
  for (const milestone of bonusMilestones(card)) {
    const reached = projectedAnnualSpend >= milestone.threshold;
    alerts.push(`Annual milestone progress: ₹${Math.min(projectedAnnualSpend, milestone.threshold).toLocaleString("en-IN")} of ₹${milestone.threshold.toLocaleString("en-IN")}${reached ? " — spend level reached" : " — including this spend"}. ${milestone.text}`);
  }
  const surchargeText = [...(card.highlights || []), ...(card.exclusions || [])].find((line) => /surcharge|convenience fee|cliff fee|processing fee/i.test(line));
  if (surchargeText) alerts.push(`Fee watchout: ${surchargeText}`);
  return {
    card,
    scenario: scenario.label,
    grossRewardValue,
    netValue,
    annualFee,
    feeWaived,
    annualThreshold,
    projectedAnnualSpend,
    capRemaining,
    excluded,
    alerts,
    rate,
    estimateNote: card.rewardCalculationNote || (rate ? (String(card.rewardLine || "").toLowerCase().includes("cashback") ? "Cashback rate parsed from the card catalogue; issuer terms and caps apply." : `Points valued illustratively at ₹${POINT_VALUE_INR.toFixed(2)} each.`) : "No numeric reward rate was available in the catalogue, so gross rewards are shown as ₹0 rather than inferred."),
  };
}

export function evaluateWallet({ cards = [], selectedIds = [], amount = 0, scenario = "other", usageByCard = {} }) {
  const selected = new Set(selectedIds);
  const walletResults = cards.filter((card) => selected.has(card.id)).map((card) => evaluateCardSpend(card, amount, scenario, usageByCard[card.id] || {}));
  const ranked = walletResults.sort((a, b) => Number(b.rate > 0) - Number(a.rate > 0) || b.netValue - a.netValue || b.grossRewardValue - a.grossRewardValue);
  const considerAdding = cards.filter((card) => !selected.has(card.id) && card.active !== false && card.applicationsOpen !== false && card.applicationsOpen !== null && card.recommendationEligible !== false)
    .map((card) => evaluateCardSpend(card, amount, scenario, {}))
    .filter((result) => result.rate > 0 && !result.excluded)
    .sort((a, b) => b.netValue - a.netValue || b.grossRewardValue - a.grossRewardValue)[0] || null;
  return { ranked, considerAdding };
}

export function exportWalletJson(wallet) {
  const cards = (wallet.cards || []).map((entry) => ({
    cardId: String(entry.cardId),
    monthlySpendUsed: asAmount(entry.monthlySpendUsed),
    quarterlySpendUsed: asAmount(entry.quarterlySpendUsed),
    annualSpendUsed: asAmount(entry.annualSpendUsed),
  }));
  return JSON.stringify({ version: 1, cards }, null, 2);
}

export function parseWalletJson(text, catalogCards) {
  let data;
  try { data = JSON.parse(String(text)); }
  catch { throw new Error("This file is not valid JSON. Choose a wallet export ending in .json."); }
  if (!data || data.version !== 1 || !Array.isArray(data.cards)) throw new Error("Wallet file format is unsupported. Import a FindMyBest wallet JSON export.");
  const knownIds = new Set(catalogCards.map((card) => card.id));
  const seen = new Set();
  const cards = [];
  for (const entry of data.cards) {
    if (!entry || typeof entry.cardId !== "string" || (catalogCards.length && !knownIds.has(entry.cardId))) throw new Error("Wallet file contains a card that is not in the current catalogue.");
    if (seen.has(entry.cardId)) throw new Error("Wallet file contains a duplicate card.");
    if (cards.length >= 30) throw new Error("A wallet import can contain no more than 30 cards.");
    for (const key of ["monthlySpendUsed", "quarterlySpendUsed", "annualSpendUsed"]) {
      if (entry[key] != null && (!Number.isFinite(Number(entry[key])) || Number(entry[key]) < 0 || Number(entry[key]) > 100_000_000)) {
        throw new Error("Wallet spend values must be between ₹0 and ₹10 crore.");
      }
    }
    seen.add(entry.cardId);
    cards.push({ cardId: entry.cardId, monthlySpendUsed: asAmount(entry.monthlySpendUsed), quarterlySpendUsed: asAmount(entry.quarterlySpendUsed), annualSpendUsed: asAmount(entry.annualSpendUsed) });
  }
  return { cards };
}

export function safeLoadWallet(storage) {
  try {
    const target = storage || (typeof window === "undefined" ? null : window.localStorage);
    const saved = target?.getItem(WALLET_STORAGE_KEY);
    return saved ? parseWalletJson(saved, []) : { cards: [] };
  } catch { return { cards: [] }; }
}

