import { searchCatalog, issuerSlug } from "./cardNavigationSearch";

const cards = [
  { id: "sbi-cashback-sbi", name: "CASHBACK SBI Card", issuer: "SBI Card" },
  { id: "sbi-elite", name: "SBI Card ELITE", issuer: "SBI Card" },
  { id: "hdfc-regalia-gold-credit-card", name: "HDFC Regalia Gold Credit Card", issuer: "HDFC Bank" },
  { id: "amex-gold", name: "American Express Gold", issuer: "American Express India" },
];

test("finds cards regardless of word order and prioritises exact names", () => {
  expect(searchCatalog(cards, "cashback sbi").cards.map(card => card.id)).toEqual(["sbi-cashback-sbi"]);
  expect(searchCatalog(cards, "SBI Card ELITE").cards[0].id).toBe("sbi-elite");
});

test("finds issuer pages and their cards using common names", () => {
  const sbi = searchCatalog(cards, "state bank of india");
  expect(sbi.issuers[0].slug).toBe("sbi-card");
  expect(sbi.cardCount).toBe(2);
  expect(searchCatalog(cards, "amex").issuers[0].slug).toBe("american-express-india");
  expect(searchCatalog(cards, "HDFC").cards[0].issuer).toBe("HDFC Bank");
  expect(issuerSlug("IDFC FIRST Bank")).toBe("idfc-first-bank");
});

test("reports total matches while limiting suggestions and handles empty searches", () => {
  const result = searchCatalog(cards, "card", 1);
  expect(result.cards).toHaveLength(1);
  expect(result.cardCount).toBeGreaterThan(1);
  expect(searchCatalog(cards, "unlisted").cardCount).toBe(0);
  expect(searchCatalog(cards, "   ").issuers).toEqual([]);
});
