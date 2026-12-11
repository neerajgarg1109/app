import { evaluateLoungeRule, readSavedLoungeSpends, readSavedWalletIds } from "./loungeCheckerEngine";
import { WALLET_STORAGE_KEY } from "./walletPickerEngine";

const gated = { domestic: { eligible: true, spend: { type: "required", amount: 50000, window: "previous_calendar_quarter" } }, settlementNote: "Use settled billed spend." };
const noSpend = { domestic: { eligible: true, spend: { type: "none" } } };

test("unlocks no-spend cards and calculates exact threshold shortfall", () => {
  expect(evaluateLoungeRule(noSpend, {}, "domestic").status).toBe("unlocked");
  expect(evaluateLoungeRule(gated, { previous_calendar_quarter: 42000 }, "domestic")).toMatchObject({ status: "locked", shortfall: 8000, label: "Locked — ₹8,000 more spend needed" });
  expect(evaluateLoungeRule(gated, { previous_calendar_quarter: 50000 }, "domestic").status).toBe("unlocked");
});

test("distinguishes access modes and mismatched spend-window data", () => {
  expect(evaluateLoungeRule(gated, { previous_three_calendar_months: 80000 }, "domestic").shortfall).toBe(50000);
  expect(evaluateLoungeRule(gated, {}, "international").status).toBe("verify");
  expect(evaluateLoungeRule({ international: { eligible: false } }, {}, "international").status).toBe("not_eligible");
});

test("reads wallet IDs and local spend values safely", () => {
  const storage = { getItem: (key) => key === WALLET_STORAGE_KEY ? JSON.stringify({ version: 1, cards: [{ cardId: "a" }, { cardId: "a" }, {}] }) : JSON.stringify({ previous_calendar_quarter: "75000", junk: 1 }) };
  expect(readSavedWalletIds(storage)).toEqual(["a"]);
  expect(readSavedLoungeSpends(storage)).toEqual({ previous_calendar_quarter: 75000 });
  expect(readSavedWalletIds({ getItem: () => "{bad" })).toEqual([]);
  expect(readSavedWalletIds({ getItem: () => { throw new Error("blocked"); } })).toEqual([]);
  expect(readSavedLoungeSpends({ getItem: () => "{bad" })).toEqual({});
});
