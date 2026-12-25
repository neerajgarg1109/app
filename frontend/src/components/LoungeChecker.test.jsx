import React, { act } from "react";
import { createRoot } from "react-dom/client";
import LoungeChecker from "./LoungeChecker";
import { WALLET_STORAGE_KEY } from "../utils/walletPickerEngine";

jest.mock("react-router-dom", () => ({ Link: ({ to, children }) => <a href={to}>{children}</a> }));
global.IS_REACT_ACT_ENVIRONMENT = true;

const originalFetch = global.fetch;
const cards = [
  { id: "axis-axis-bank-ace-credit-card", name: "Axis ACE", issuer: "Axis Bank" },
  { id: "other", name: "Other card", issuer: "Other Bank" },
];
let container, root;

beforeEach(() => {
  window.location.hash = "#/lounge-checker?embedded=1";
  global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => cards });
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
});

afterEach(async () => {
  await act(async () => root.unmount());
  container.remove();
  localStorage.clear();
  global.fetch = originalFetch;
  window.location.hash = "";
});

test("saved wallet filtering respects deselection and preserves separate manual selections", async () => {
  const stored = JSON.stringify({ version: 1, cards: [{ cardId: cards[0].id }] });
  localStorage.setItem(WALLET_STORAGE_KEY, stored);
  await act(async () => root.render(<LoungeChecker />));
  expect(container.querySelector("header, nav, h1")).toBeNull();
  expect(container.querySelector('a[href$="/wallet-picker/"]').target).toBe("_top");
  expect(container.querySelector('a[href*="/cards/axis-"]').target).toBe("_top");
  const [walletOnly, ace, other] = container.querySelectorAll('input[type="checkbox"]');
  await act(async () => other.click());
  expect(container.querySelectorAll("article")).toHaveLength(2);
  await act(async () => walletOnly.click());
  expect(container.querySelectorAll("article")).toHaveLength(1);
  await act(async () => ace.click());
  expect(container.querySelectorAll("article")).toHaveLength(0);
  await act(async () => walletOnly.click());
  expect(container.querySelector("article h3").textContent).toBe("Other card");
  await act(async () => container.querySelector('button[aria-label="Remove Other card from this check"]').click());
  expect(container.querySelectorAll("article")).toHaveLength(0);
  expect(localStorage.getItem(WALLET_STORAGE_KEY)).toBe(stored);
});

test("offers a way back from an empty wallet filter", async () => {
  await act(async () => root.render(<LoungeChecker />));
  await act(async () => container.querySelector('input[type="checkbox"]').click());
  expect(container.textContent).toMatch(/wallet is empty/i);
  const reset = Array.from(container.querySelectorAll("button")).find(item => item.textContent === "Clear filters");
  await act(async () => reset.click());
  expect(container.textContent).toContain("Axis ACE");
  expect(container.querySelector('input[type="checkbox"]').checked).toBe(false);
});

test("uses issuer-sourced catalog rules for a newly verified card", async () => {
  const verified = {
    id: "verified", name: "Verified Business", issuer: "Test Bank",
    verifiedLoungeTerms: {
      domestic: { eligible: true, visits: "2 visits per quarter", spend: { type: "required", amount: 75000, window: "previous_calendar_quarter" } },
      international: { eligible: null },
      settlementNote: "Verify settled eligible spending.",
      sources: ["https://bank.example/terms"],
    },
  };
  global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => [verified] });
  await act(async () => root.render(<LoungeChecker />));
  await act(async () => container.querySelectorAll('input[type="checkbox"]')[1].click());
  expect(container.querySelector("article").textContent).toMatch(/Locked/);
  expect(container.querySelector('a[href="https://bank.example/terms"]')).not.toBeNull();
});
