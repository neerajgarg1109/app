import { matchesCategory } from "./categoryMatch";

test("partner metadata places secured fintech cards in both directories", () => {
  const zet = { name: "DCB ZET Credit Card", coBrandPartner: "ZET", secured: true };
  expect(matchesCategory(zet, "co-branded")).toBe(true);
  expect(matchesCategory(zet, "fintech")).toBe(true);
  expect(matchesCategory(zet, "secured")).toBe(true);
});
