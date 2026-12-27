import React, { act } from "react";
import { createRoot } from "react-dom/client";
import IssuerHelp from "./IssuerHelp";

jest.mock("react-router-dom", () => ({ Link: ({ to, children, ...props }) => <a href={to} {...props}>{children}</a> }));

global.IS_REACT_ACT_ENVIRONMENT = true;

test("shows only sourced issuer support and filters it", async () => {
  const container = document.createElement("div");
  document.body.appendChild(container);
  const root = createRoot(container);
  await act(async () => root.render(<IssuerHelp />));
  expect(container.textContent).toContain("SBI Card");
  expect(container.textContent).toContain("Before closing a card");
  expect(container.querySelector('a[href$="/guides/close-credit-card-india/"]')).not.toBeNull();
  expect(container.querySelector('a[href$="/guides/close-sbi-card-credit-card/"]')).not.toBeNull();
  expect(container.querySelector('a[href$="/guides/close-hdfc-bank-credit-card/"]')).not.toBeNull();
  const input = container.querySelector('input[aria-label="Search issuers"]');
  await act(async () => {
    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
    setter.call(input, "ICICI");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
  expect(container.querySelector("main").textContent).toContain("ICICI Bank");
  expect(container.querySelector("main").textContent).not.toContain("SBI Card");
  await act(async () => root.unmount());
  container.remove();
});

test("embedded issuer search announces empty results and restores the directory", async () => {
  window.location.hash = "#/help/issuers?embedded=1";
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<IssuerHelp />));
  expect(container.querySelector("header, h1, nav")).toBeNull();
  const input = container.querySelector('input[aria-label="Search issuers"]');
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, "unknown issuer");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
  expect(container.querySelector('[role="status"]').textContent).toContain("No issuers found");
  const reset = Array.from(container.querySelectorAll("button")).find(el => el.textContent === "Show all issuers");
  await act(async () => reset.click());
  expect(input.value).toBe("");
  expect(container.querySelector('a[href$="/guides/close-sbi-card-credit-card/"]').target).toBe("_top");
  await act(async () => root.unmount());
  window.location.hash = "";
});
