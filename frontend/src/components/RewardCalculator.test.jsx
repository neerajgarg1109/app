import React, { act } from "react";
import { createRoot } from "react-dom/client";
import RewardCalculator from "./RewardCalculator";
import { calculateCardRewards, getCards } from "../api";

jest.mock("../api", () => ({ getCards: jest.fn(), calculateCardRewards: jest.fn() }));
let mockSearch = "";
jest.mock("react-router-dom", () => ({ useLocation: () => ({ search: mockSearch }), Link: ({ to, children, ...props }) => <a href={to} {...props}>{children}</a> }));
global.IS_REACT_ACT_ENVIRONMENT = true;

test("requires a selected card and positive spend", async () => {
  getCards.mockResolvedValue([{ id: "one", name: "Card One", issuer: "Bank" }]);
  const container = document.createElement("div"); document.body.appendChild(container); const root = createRoot(container);
  await act(async () => root.render(<RewardCalculator />));
  await act(async () => container.querySelector("main form").dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })));
  expect(container.textContent).toContain("Select at least one card");
  await act(async () => root.unmount()); container.remove();
});

test("submits selected card and shows comparative valuations", async () => {
  getCards.mockResolvedValue([{ id: "one", name: "Card One", issuer: "Bank" }]);
  calculateCardRewards.mockResolvedValue({
    assumptions: { note: "Illustrative values" },
    results: [{ card_id: "one", card_name: "Card One", issuer: "Bank", reward_currency: "Points", reward_type: "points", points_earned: 100, effective_value_inr: 80, valuations: { transfer_partner: 80, statement_credit: 25, voucher: 40 }, rationale: "Published rate." }],
  });
  const container = document.createElement("div"); document.body.appendChild(container); const root = createRoot(container);
  await act(async () => root.render(<RewardCalculator />));
  await act(async () => { container.querySelector('input[type="checkbox"]').click(); });
  await act(async () => { const input = container.querySelector('input[aria-label="Transaction amount"]'); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, "1000"); input.dispatchEvent(new Event("input", { bubbles: true })); });
  await act(async () => container.querySelector("main form").dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })));
  expect(calculateCardRewards).toHaveBeenCalledWith({ card_ids: ["one"], category: "dining", amount: 1000, redemption_preference: "transfer_partner" });
  expect(container.textContent).toContain("Statement credit*");
  expect(container.textContent).toContain("Card One");
  expect(document.activeElement).toBe(container.querySelector("#reward-results"));
  await act(async () => container.querySelector('input[type="checkbox"]').click());
  expect(container.querySelector("#reward-results")).toBeNull();
  await act(async () => root.unmount()); container.remove();
});

test("preselects a deep-linked card outside the default results", async () => {
  mockSearch = "?embedded=1&card=chosen";
  const cards = Array.from({ length: 21 }, (_, i) => ({ id: String(i), name: "Other " + i }));
  getCards.mockResolvedValue([...cards, { id: "chosen", name: "Selected Card" }]);
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<RewardCalculator />));
  expect(container.textContent).toContain("Selected Card");
  expect(container.querySelector('input[type="checkbox"]').checked).toBe(true);
  await act(async () => root.unmount());
  mockSearch = "";
});

test("a filtered-out card stays visible and removable, and the entire catalogue can be browsed", async () => {
  mockSearch = "?embedded=1";
  getCards.mockResolvedValue(Array.from({ length: 25 }, (_, i) => ({ id: String(i), name: "Sample " + i, issuer: "Bank" })));
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<RewardCalculator />));
  expect(container.querySelector("header, nav, h1")).toBeNull();
  expect(container.querySelectorAll('input[type="checkbox"]')).toHaveLength(20);
  const more = Array.from(container.querySelectorAll("button")).find(el => el.textContent.includes("Show all"));
  await act(async () => more.click());
  const rows = container.querySelectorAll('input[type="checkbox"]');
  expect(rows).toHaveLength(25);
  await act(async () => rows[24].click());
  const query = container.querySelector('input[aria-label="Search cards"]');
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(query, "no matches");
    query.dispatchEvent(new Event("input", { bubbles: true }));
  });
  expect(container.querySelector('[role="status"]').textContent).toMatch(/No matching cards/);
  await act(async () => container.querySelector('[aria-label="Remove Sample 24"]').click());
  expect(container.textContent).not.toContain("Sample 24");
  await act(async () => root.unmount());
  mockSearch = "";
});

test("distinguishes catalogue failure from a search with no results", async () => {
  getCards.mockRejectedValueOnce(new Error("Offline"));
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<RewardCalculator />));
  expect(container.querySelector('[role="alert"]').textContent).toContain("Refresh the page");
  expect(container.textContent).not.toContain("No matching cards");
  expect(container.querySelector("form button").disabled).toBe(true);
  await act(async () => root.unmount());
});
