import React, { act } from "react";
import { createRoot } from "react-dom/client";
import MccChecker from "./MccChecker";

jest.mock("react-router-dom", () => ({ Link: ({ to, children }) => <a href={to}>{children}</a> }));
global.IS_REACT_ACT_ENVIRONMENT = true;
const originalFetch = global.fetch;
let container, root;

beforeEach(async () => {
  window.location.hash = "#/mcc-checker?embedded=1";
  global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => [] });
  container = document.createElement("div");
  document.body.appendChild(container);
  root = createRoot(container);
  await act(async () => root.render(<MccChecker />));
});

afterEach(async () => {
  await act(async () => root.unmount());
  container.remove();
  window.location.hash = "";
  global.fetch = originalFetch;
});

async function submit(field, value) {
  await act(async () => {
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(field), "value").set.call(field, value);
    field.dispatchEvent(new Event("input", { bubbles: true }));
  });
  await act(async () => field.form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })));
}

test("keyboard lookup gives a choice for broad keywords and opens an exact result for a single match", async () => {
  expect(container.querySelector("header, nav, h1")).toBeNull();
  expect(container.querySelector("#mcc-tab-scan").getAttribute("aria-selected")).toBe("true");
  await act(async () => container.querySelector("#mcc-tab-search").click());
  const search = container.querySelector('[aria-label="Search MCC codes"]');
  expect(search.labels[0].textContent).toMatch(/four-digit MCC/i);
  await submit(search, "grocery");
  expect(container.querySelector('[role="status"]').textContent).toMatch(/Choose a matching/);
  expect(document.activeElement).toBe(container.querySelector("#mcc-matches button"));
  await submit(search, "supermarket");
  expect(document.activeElement.getAttribute("aria-label")).toBe("Lookup result");
  expect(document.activeElement.textContent).toContain("5411");
  await submit(search, "unlisted-keyword");
  expect(container.querySelector('[aria-label="Lookup result"]')).toBeNull();
  expect(container.querySelector('[role="status"]').textContent).toMatch(/No category found/);
});

test("annotates missing or invalid payloads, then clears the error when QR text is valid", async () => {
  await act(async () => container.querySelector("#mcc-tab-paste").click());
  const field = container.querySelector("textarea");
  await submit(field, "");
  expect(document.getElementById(field.getAttribute("aria-describedby")).textContent).toMatch(/Paste QR text/);
  await submit(field, "not a payment code");
  expect(field.getAttribute("aria-invalid")).toBe("true");
  expect(container.querySelector('[aria-label="Lookup result"]')).toBeNull();
  await submit(field, "upi://pay?pa=shop@bank&mc=5411");
  expect(container.querySelector('[role="alert"]')).toBeNull();
  expect(container.querySelector('[aria-label="Lookup result"]').textContent).toContain("Grocery stores and supermarkets");
  expect(container.querySelector('a[href$="/calculator/"]').target).toBe("_top");
});

test("search tab surfaces indicative Indian brand MCC suggestions without claiming certainty", async () => {
  await act(async () => container.querySelector("#mcc-tab-search").click());
  const search = container.querySelector('[aria-label="Search MCC codes"]');
  await act(async () => {
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(search), "value").set.call(search, "swiggy");
    search.dispatchEvent(new Event("input", { bubbles: true }));
  });
  const brandBox = container.querySelector('[aria-label="Indicative brand MCC matches"]');
  expect(brandBox).not.toBeNull();
  expect(brandBox.textContent).toMatch(/indicative/i);
  expect(brandBox.textContent).toContain("Swiggy");
  expect(brandBox.textContent).toContain("5812");
  await act(async () => brandBox.querySelector("button").click());
  expect(container.querySelector('[aria-label="Lookup result"]').textContent).toContain("5812");
});

test("search tab resolves Hinglish everyday terms to valid indicative MCCs", async () => {
  await act(async () => container.querySelector("#mcc-tab-search").click());
  const search = container.querySelector('[aria-label="Search MCC codes"]');
  for (const [term, expectedCode] of [["bijli", "4900"], ["kirana", "5411"], ["dawai", "5912"]]) {
    await act(async () => {
      Object.getOwnPropertyDescriptor(Object.getPrototypeOf(search), "value").set.call(search, term);
      search.dispatchEvent(new Event("input", { bubbles: true }));
    });
    const brandBox = container.querySelector('[aria-label="Indicative brand MCC matches"]');
    expect(brandBox).not.toBeNull();
    expect(brandBox.textContent).toContain(expectedCode);
  }
});
