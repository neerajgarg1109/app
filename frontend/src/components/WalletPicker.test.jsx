import React, { act } from "react";
import { createRoot } from "react-dom/client";
import WalletPicker from "./WalletPicker";
import { WALLET_STORAGE_KEY } from "../utils/walletPickerEngine";

jest.mock("react-router-dom", () => ({ Link: ({ to, children }) => <a href={to}>{children}</a> }));
global.IS_REACT_ACT_ENVIRONMENT = true;

const originalFetch = global.fetch;
const originalWallet = JSON.stringify({ version: 1, cards: [{ cardId: "saved", monthlySpendUsed: 750 }] });
let container, root;

beforeEach(() => {
  window.location.hash = "#/wallet-picker?embedded=1";
  localStorage.setItem(WALLET_STORAGE_KEY, originalWallet);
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

async function renderWallet(cards, ok = true) {
  global.fetch = jest.fn().mockResolvedValue({ ok, json: async () => cards });
  await act(async () => root.render(<WalletPicker />));
}

async function change(label, value) {
  const field = container.querySelector(`[aria-label="${label}"]`);
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(field, value);
    field.dispatchEvent(new Event("input", { bubbles: true }));
  });
}

test.each([false, true])("protects a saved wallet on a failed or empty catalogue (ok %s)", async (ok) => {
  await renderWallet([], ok);
  expect(localStorage.getItem(WALLET_STORAGE_KEY)).toBe(originalWallet);
  expect(container.querySelector('[role="alert"]').textContent).toMatch(/catalogue/i);
  expect(container.querySelector('input[type="file"]').disabled).toBe(true);
});

test("adding a preset keeps existing cards and monthly usage, even while results are filtered", async () => {
  await renderWallet([
    { id: "saved", name: "Existing card", issuer: "Bank" },
    { id: "new", name: "Sample card", bestFor: ["cashback"], issuer: "Bank" },
  ]);
  expect(container.querySelector("header, nav, h1")).toBeNull();
  await change("Find a card to add", "missing card");
  expect(container.textContent).toMatch(/No cards found/);
  const preset = Array.from(container.querySelectorAll("button")).find(el => el.textContent === "Cashback Starter");
  await act(async () => preset.click());
  expect(JSON.parse(localStorage.getItem(WALLET_STORAGE_KEY)).cards).toMatchObject([
    { cardId: "saved", monthlySpendUsed: 750 }, { cardId: "new" },
  ]);
  await act(async () => preset.click());
  expect(JSON.parse(localStorage.getItem(WALLET_STORAGE_KEY)).cards).toHaveLength(2);
});

test("prevents partial MCC fallback and invalidates old estimates on purchase and usage changes", async () => {
  await renderWallet([{ id: "saved", name: "Existing card", issuer: "Bank", rewardLine: "1% cashback" }]);
  const submit = () => act(async () => container.querySelector("form button").click());
  const code = "Optional four-digit MCC";
  await change(code, "541");
  await submit();
  expect(container.querySelector('[role="alert"]').textContent).toMatch(/four MCC digits/i);
  expect(container.textContent).not.toContain("Best match for");
  await change(code, "5411");
  await submit();
  expect(container.textContent).toContain("5411 · Grocery stores and supermarkets");
  expect(container.querySelector('a[href$="/cards/saved/"]').target).toBe("_top");
  await change("Spend amount in rupees", "2300");
  expect(container.textContent).not.toContain("Best match for");
  await submit();
  await change("Existing card spend used this month", "900");
  expect(container.textContent).not.toContain("Best match for");
  await change(code, "");
  expect(container.querySelector('[aria-label="Spend category"]').disabled).toBe(false);
});
