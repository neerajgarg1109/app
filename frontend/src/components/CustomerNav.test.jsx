import React, { act } from "react";
import { createRoot } from "react-dom/client";
import SiteHeader from "./SiteHeader";
jest.mock("react-router-dom", () => ({ Link: ({ to, children, ...props }) => <a href={to} {...props}>{children}</a> }));
global.IS_REACT_ACT_ENVIRONMENT = true;

test("renders the single-row Apple-style navigation with curtains and quiz CTA", async () => {
  window.location.hash = "#/";
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<SiteHeader />));

  const topLinks = Array.from(container.querySelectorAll(".main-navigation-links .nav-top-link:not(.nav-mobile-only-cta)"));
  expect(topLinks.map((a) => a.getAttribute("href"))).toEqual(["/catalog/", "/compare/", "/calculator/", "/lounges/", "/guides/"]);
  expect(topLinks.map((a) => a.textContent.replace("›", "").trim())).toEqual(["Cards", "Compare", "Tools", "Lounges", "Guides & News"]);
  expect(container.querySelector(".nav-quiz-cta").getAttribute("href")).toBe("/quiz/");
  expect(container.querySelector(".nav-quiz-cta").textContent).toBe("Find My Card");
  expect(container.querySelector("#nav-curtain-cards a[href='/categories/cashback/']")).toBeTruthy();
  expect(container.querySelector("#nav-curtain-cards a[href='/issuers/hdfc-bank/']")).toBeTruthy();
  expect(container.querySelector("#nav-curtain-tools a[href='/reward-calculator/']")).toBeTruthy();
  expect(container.querySelector("#nav-curtain-tools a[href='/mcc-checker/']")).toBeTruthy();
  expect(container.textContent).not.toContain("Close a card");
  expect(container.textContent).not.toContain("Invite-only");
  await act(async () => root.unmount());
});

test("opens and closes desktop mega-menu curtains and restores focus on Escape", async () => {
  window.location.hash = "#/";
  const container = document.createElement("div");
  document.body.append(container);
  const root = createRoot(container);
  await act(async () => root.render(<SiteHeader />));

  const cardsTrigger = container.querySelector('[data-curtain-trigger="cards"]');
  const cardsCurtain = container.querySelector("#nav-curtain-cards");
  expect(cardsCurtain.hidden).toBe(true);
  await act(async () => cardsTrigger.click());
  expect(cardsCurtain.hidden).toBe(false);
  expect(cardsTrigger.getAttribute("aria-expanded")).toBe("true");
  expect(container.querySelector(".site-topbar").classList.contains("has-open-curtain")).toBe(true);
  await act(async () => {
    cardsTrigger.focus();
    cardsTrigger.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
  });
  expect(cardsCurtain.hidden).toBe(true);
  expect(cardsTrigger.getAttribute("aria-expanded")).toBe("false");
  expect(document.activeElement).toBe(cardsTrigger);
  await act(async () => root.unmount());
  container.remove();
});

test("marks active top-level item across quiz, tool, and browse routes", async () => {
  for (const [hash, selector] of [
    ["#/quiz", '.nav-quiz-cta'],
    ["#/reward-calculator", '[data-curtain-trigger="tools"]'],
    ["#/wallet-picker", '[data-curtain-trigger="tools"]'],
    ["#/lounge-checker", '[data-curtain-trigger="tools"]'],
    ["#/cards", '[data-curtain-trigger="cards"]'],
    ["#/cards?mode=compare", '.nav-top-link[href="/compare/"]'],
  ]) {
    window.location.hash = hash;
    const container = document.createElement("div");
    const root = createRoot(container);
    await act(async () => root.render(<SiteHeader />));
    expect(container.querySelector(selector).getAttribute("aria-current")).toBe("page");
    await act(async () => root.unmount());
  }
});

test("opens Search curtain with Quick Links, searches live, and restores focus to toggle on Escape", async () => {
  const originalFetch = global.fetch;
  global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => [
    { id: "sbi-cashback-sbi", name: "CASHBACK SBI Card", issuer: "SBI Card" },
    { id: "sbi-elite", name: "SBI Card ELITE", issuer: "SBI Card" },
  ] });
  const container = document.createElement("div");
  document.body.append(container);
  const root = createRoot(container);
  await act(async () => root.render(<SiteHeader />));

  const toggle = container.querySelector(".header-search-toggle");
  const curtain = container.querySelector("#nav-search-curtain");
  const input = container.querySelector("#nav-card-query");
  await act(async () => toggle.click());
  expect(curtain.hidden).toBe(false);
  expect(container.querySelector(".nav-search-quicklinks")).toBeTruthy();
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, "SBI");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
  expect(container.querySelector(".nav-search-quicklinks")).toBeNull();
  expect(container.querySelector('.nav-search-results a[href$="/issuers/sbi-card/"]')).toBeTruthy();
  expect(container.querySelector('.nav-search-results a[href$="/cards/sbi-cashback-sbi/"]')).toBeTruthy();
  await act(async () => input.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true })));
  expect(curtain.hidden).toBe(true);
  expect(document.activeElement).toBe(toggle);
  await act(async () => root.unmount());
  container.remove();
  global.fetch = originalFetch;
});

test("expands issuer and card results without changing the page", async () => {
  const originalFetch = global.fetch;
  global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () =>
    Array.from({ length: 8 }, (_, i) => ({ id: `bank-${i}`, name: `Bank Card ${i}`, issuer: `Bank ${i}` })) });
  const container = document.createElement("div");
  document.body.append(container);
  const root = createRoot(container);
  await act(async () => root.render(<SiteHeader />));

  const input = container.querySelector("#nav-card-query");
  await act(async () => input.focus());
  await act(async () => {
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, "bank");
    input.dispatchEvent(new Event("input", { bubbles: true }));
  });
  expect(container.querySelectorAll('[data-search-group="issuers"] a')).toHaveLength(4);
  await act(async () => container.querySelector('[data-search-group="issuers"] button').click());
  expect(container.querySelectorAll('[data-search-group="issuers"] a')).toHaveLength(8);
  expect(document.activeElement).toBe(container.querySelector('[data-search-group="issuers"] li:nth-child(5) a'));
  await act(async () => container.querySelector('[data-search-group="cards"] button').click());
  expect(container.querySelectorAll('[data-search-group="cards"] a')).toHaveLength(8);
  expect(document.activeElement).toBe(container.querySelector('[data-search-group="cards"] li:nth-child(7) a'));
  await act(async () => root.unmount());
  container.remove();
  global.fetch = originalFetch;
});

test("opens mobile full-screen takeover, drills into Tools, goes back, and closes when search opens", async () => {
  const originalFetch = global.fetch;
  global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => [] });
  const container = document.createElement("div");
  document.body.append(container);
  const root = createRoot(container);
  await act(async () => root.render(<SiteHeader />));

  const menu = container.querySelector(".header-menu-toggle");
  const nav = container.querySelector("#site-main-navigation");
  await act(async () => menu.click());
  expect(menu.getAttribute("aria-expanded")).toBe("true");
  expect(nav.classList.contains("is-mobile-open")).toBe(true);
  expect(document.body.classList.contains("nav-scroll-lock")).toBe(true);

  await act(async () => container.querySelector('[data-curtain-trigger="tools"]').click());
  expect(nav.getAttribute("data-mobile-view")).toBe("tools");
  expect(container.querySelector("#nav-curtain-tools").hidden).toBe(false);
  await act(async () => container.querySelector(".nav-mobile-back").click());
  expect(nav.getAttribute("data-mobile-view")).toBeNull();

  await act(async () => container.querySelector("#nav-card-query").focus());
  expect(menu.getAttribute("aria-expanded")).toBe("false");
  expect(nav.classList.contains("is-mobile-open")).toBe(false);
  expect(document.body.classList.contains("nav-scroll-lock")).toBe(false);
  await act(async () => root.unmount());
  container.remove();
  global.fetch = originalFetch;
});
