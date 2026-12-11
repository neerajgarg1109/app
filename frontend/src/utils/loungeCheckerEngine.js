import { WALLET_STORAGE_KEY } from "./walletPickerEngine";

export const LOUNGE_SPEND_STORAGE_KEY = "findmybest.lounge-checker.v1";

export function readSavedWalletIds(storage) {
  try {
    const target = storage || (typeof window === "undefined" ? null : window.localStorage);
    const raw = target?.getItem(WALLET_STORAGE_KEY);
    if (!raw) return [];
    const wallet = JSON.parse(raw);
    if (!wallet || wallet.version !== 1 || !Array.isArray(wallet.cards)) return [];
    return [...new Set(wallet.cards.filter((entry) => entry && typeof entry.cardId === "string").map((entry) => entry.cardId))].slice(0, 30);
  } catch { return []; }
}

export function readSavedLoungeSpends(storage) {
  try {
    const target = storage || (typeof window === "undefined" ? null : window.localStorage);
    const parsed = JSON.parse(target?.getItem(LOUNGE_SPEND_STORAGE_KEY) || "{}");
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return {};
    return Object.fromEntries(Object.entries(parsed).filter(([key, value]) => ["previous_calendar_quarter", "previous_three_calendar_months", "same_calendar_quarter", "previous_calendar_month", "billing_cycle"].includes(key) && Number.isFinite(Number(value)) && Number(value) >= 0).map(([key, value]) => [key, Math.min(Number(value), 100_000_000)]));
  } catch { return {}; }
}

export function evaluateLoungeRule(rule, spends = {}, accessMode = "domestic") {
  if (!rule) return { status: "verify", label: "Check issuer terms", shortfall: null, note: "This card has no verified lounge rule in our dataset. Check the current issuer terms." };
  const access = rule[accessMode];
  if (access?.eligible === false) return { status: "not_eligible", label: "No listed complimentary access", shortfall: null, note: "The checked issuer source does not list complimentary access for this mode." };
  if (!access || access.eligible == null) return { status: "verify", label: "Check issuer terms", shortfall: null, note: "Lounge access for this mode is not confirmed in the available card terms." };
  const spendRule = access.spend || { type: "verify" };
  if (spendRule.type === "none") return { status: "unlocked", label: "Unlocked — no spend test listed", shortfall: 0, note: "No spend threshold is listed for this access mode in the checked issuer source." };
  if (spendRule.type !== "required" || !Number.isFinite(Number(spendRule.amount)) || !spendRule.window || spendRule.window === "unknown") return { status: "verify", label: "Check issuer terms", shortfall: null, note: rule.settlementNote || "The spend window or threshold is not confirmed; verify with the issuer before travel." };
  const entered = Number(spends[spendRule.window] || 0);
  const shortfall = Math.max(0, Number(spendRule.amount) - (Number.isFinite(entered) && entered > 0 ? entered : 0));
  if (shortfall > 0) return { status: "locked", label: `Locked — ₹${shortfall.toLocaleString("en-IN")} more spend needed`, shortfall, note: `${rule.settlementNote || "Confirm eligible transactions with the issuer."} This estimate uses the entered amount for ${spendRule.window.replaceAll("_", " ")}.` };
  return { status: "unlocked", label: "Unlocked — spend threshold met", shortfall: 0, note: rule.settlementNote || "Confirm settled eligible spend and lounge terminal acceptance before travel." };
}
