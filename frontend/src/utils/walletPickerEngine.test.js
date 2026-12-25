import {
  evaluateCardSpend,
  evaluateWallet,
  exportWalletJson,
  parseWalletJson,
  safeLoadWallet,
} from "./walletPickerEngine";

const cards = [
  {
    id: "online-cashback", name: "Online Cashback", active: true, applicationsOpen: true,
    rewardLine: "5% online and 1% offline cashback on eligible purchases",
    bestFor: ["cashback", "online", "shopping"], annualFeeAmount: 999,
    annualFee: "₹999 + GST (waived on ₹2 lakh eligible annual spend)",
    highlights: ["Online cashback capped at ₹1,000 per statement cycle.", "A 2% surcharge may apply to selected transaction types."],
    exclusions: ["No cashback on utilities, rent or fuel."],
  },
  {
    id: "upi-cashback", name: "UPI Cashback", active: true, applicationsOpen: true,
    rewardLine: "2% cashback on UPI spends", bestFor: ["upi"], annualFeeAmount: 0,
    highlights: [], exclusions: [],
  },
  {
    id: "dining-points", name: "Dining Points", active: true, applicationsOpen: true,
    rewardLine: "10 points per ₹100 on dining and groceries", bestFor: ["dining", "grocery"],
    annualFeeAmount: 0, highlights: [], exclusions: [],
  },
];

describe("wallet picker spend engine", () => {
  test("ranks cards by category for online, UPI and dining spend", () => {
    const noFeeCards = cards.map((card) => ({ ...card, annualFeeAmount: 0, lifetimeFree: true }));
    const wallet = evaluateWallet({ cards: noFeeCards, selectedIds: cards.map((card) => card.id), amount: 5000, scenario: "online" });
    expect(wallet.ranked[0].card.id).toBe("online-cashback");
    expect(wallet.ranked[0].grossRewardValue).toBe(250);

    const upi = evaluateWallet({ cards: noFeeCards, selectedIds: cards.map((card) => card.id), amount: 5000, scenario: "upi" });
    expect(upi.ranked[0].card.id).toBe("upi-cashback");
    expect(upi.ranked[0].grossRewardValue).toBe(100);

    const dining = evaluateWallet({ cards: noFeeCards, selectedIds: cards.map((card) => card.id), amount: 5000, scenario: "dining" });
    expect(dining.ranked[0].card.id).toBe("dining-points");
    expect(dining.ranked[0].grossRewardValue).toBe(125);
  });

  test("applies a monthly reward cap and flags exclusions and fee watchouts", () => {
    const capped = evaluateCardSpend(cards[0], 5000, "online", { monthlySpendUsed: 20000, annualSpendUsed: 195000 });
    expect(capped.grossRewardValue).toBe(0);
    expect(capped.alerts.some((alert) => /cap reached/i.test(alert))).toBe(true);
    expect(capped.feeWaived).toBe(true);

    const excluded = evaluateCardSpend(cards[0], 5000, "utility", {});
    expect(excluded.excluded).toBe(true);
    expect(excluded.grossRewardValue).toBe(0);
    expect(excluded.alerts.join(" ")).toMatch(/utilities/i);
    expect(capped.alerts.join(" ")).toMatch(/surcharge/i);
    expect(evaluateCardSpend(cards[0], 1000, "5541").excluded).toBe(true);
  });

  test("does not suggest restricted cards or estimate conditional rewards", () => {
    const restricted = { ...cards[1], id: "restricted", recommendationEligible: false };
    const conditional = { ...cards[1], id: "conditional", rewardLine: "3% cashback on eligible UPI purchases", rewardCalculationNote: "Cycle cap depends on other spending." };
    const result = evaluateWallet({ cards: [restricted, conditional, cards[0]], selectedIds: [cards[0].id], amount: 5000, scenario: "upi" });
    expect(result.considerAdding).toBeNull();
    expect(evaluateWallet({ cards: [restricted], selectedIds: ["restricted"], amount: 5000, scenario: "upi" }).ranked[0].card.id).toBe("restricted");
    const estimate = evaluateCardSpend(conditional, 5000, "upi");
    expect(estimate.grossRewardValue).toBe(0);
    expect(estimate.estimateNote).toMatch(/cycle cap/i);
  });

  test("recognises Indian-formatted annual waiver amounts", () => {
    const estimate = evaluateCardSpend({ ...cards[0], annualFee: "₹1,000 + taxes (waived on ₹4,00,000 eligible annual spend)" }, 5000, "online", { annualSpendUsed: 395000 });
    expect(estimate.annualThreshold).toBe(400000);
    expect(estimate.feeWaived).toBe(true);
  });

  test("exports and imports wallet JSON and rejects malformed or unknown data", () => {
    const wallet = { cards: [{ cardId: cards[0].id, monthlySpendUsed: 1234, quarterlySpendUsed: 0, annualSpendUsed: 5678 }] };
    const json = exportWalletJson(wallet);
    expect(parseWalletJson(json, cards)).toEqual(wallet);
    expect(() => parseWalletJson("{nope", cards)).toThrow(/not valid JSON/i);
    expect(() => parseWalletJson(JSON.stringify({ version: 1, cards: [{ cardId: "unknown" }] }), cards)).toThrow(/not in the current catalogue/i);
  });

  test("uses an empty in-memory wallet if browser storage is unavailable", () => {
    expect(safeLoadWallet({ getItem: () => { throw new Error("blocked"); } })).toEqual({ cards: [] });
  });
});
