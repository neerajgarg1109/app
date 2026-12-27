import React, { act } from "react";
import { createRoot } from "react-dom/client";
import CustomerNav from "./CustomerNav";
import HeaderBrand from "./HeaderBrand";
jest.mock("react-router-dom", () => ({Link: ({to, children, ...props}) => <a href={to} {...props}>{children}</a>}));
global.IS_REACT_ACT_ENVIRONMENT = true;
test("shows distinct value and reward calculators in navigation", async () => {
 window.location.hash = "#/";
 const container = document.createElement("div"); const root = createRoot(container);
 await act(async () => root.render(<CustomerNav />));
 const links = Array.from(container.querySelectorAll(".main-navigation-links a:not(.nav-search-trigger)"));
 expect(links.map(a => a.getAttribute("href"))).toEqual(["/", "/catalog/", "/compare/", "/quiz/", "/calculator/", "/guides/", "/reward-calculator/", "/mcc-checker/", "/wallet-picker/", "/lounge-checker/", "/lounges/"]);
 expect(container.querySelectorAll(".main-navigation-links > a")).toHaveLength(11);
 expect(container.querySelector(".nav-toggle")).toBeNull();
 expect(container.querySelector("#nav-tools")).toBeNull();
 expect(links[4].textContent).toContain("Value Calculator");
 expect(links[6].textContent).toBe("Reward & Transfer Calculator");
 expect(links[0].getAttribute("aria-current")).toBe("page");
 expect(container.textContent).not.toContain("Close a card");
 expect(container.textContent).not.toContain("Invite-only");
 await act(async () => root.unmount());
});

test("marks the quiz navigation item active on its route", async () => {
 window.location.hash = "#/quiz";
 const container = document.createElement("div"); const root = createRoot(container);
 await act(async () => root.render(<CustomerNav />));
 expect(container.querySelector('a[href="/quiz/"]').getAttribute("aria-current")).toBe("page");
 await act(async () => root.unmount());
});

test("marks the reward calculator navigation item active on its route", async () => {
 window.location.hash = "#/reward-calculator";
 const container = document.createElement("div"); const root = createRoot(container);
 await act(async () => root.render(<CustomerNav />));
 expect(container.querySelector('a[href="/reward-calculator/"]').getAttribute("aria-current")).toBe("page");
 await act(async () => root.unmount());
});

test("marks the wallet picker navigation item active on its route", async () => {
 window.location.hash = "#/wallet-picker";
 const container = document.createElement("div"); const root = createRoot(container);
 await act(async () => root.render(<CustomerNav />));
 expect(container.querySelector('a[href="/wallet-picker/"]').getAttribute("aria-current")).toBe("page");
 await act(async () => root.unmount());
});

test("marks the lounge checker navigation item active on its route", async () => {
 window.location.hash = "#/lounge-checker";
 const container = document.createElement("div"); const root = createRoot(container);
 await act(async () => root.render(<CustomerNav />));
 expect(container.querySelector('a[href="/lounge-checker/"]').getAttribute("aria-current")).toBe("page");
 await act(async () => root.unmount());
});

test("searches cards and issuers from the navigation and restores focus on Escape", async () => {
 const originalFetch = global.fetch;
 global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => [
   { id: "sbi-cashback-sbi", name: "CASHBACK SBI Card", issuer: "SBI Card" },
   { id: "sbi-elite", name: "SBI Card ELITE", issuer: "SBI Card" },
 ] });
 const container = document.createElement("div"); document.body.append(container);
 const root = createRoot(container);
 await act(async () => root.render(<><header><HeaderBrand /></header><CustomerNav /></>));
 const input = container.querySelector("#nav-card-query");
 await act(async () => input.focus());
 expect(document.activeElement).toBe(input);
 expect(input.getAttribute("aria-expanded")).toBe("true");
 await act(async () => {
   Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set.call(input, "SBI");
   input.dispatchEvent(new Event("input", { bubbles: true }));
 });
 expect(container.querySelector('.nav-search-results a[href$="/issuers/sbi-card/"]')).toBeTruthy();
 expect(container.querySelector('.nav-search-results a[href$="/cards/sbi-cashback-sbi/"]')).toBeTruthy();
 await act(async () => input.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true })));
 expect(input.getAttribute("aria-expanded")).toBe("false");
 expect(document.activeElement).toBe(input);
 await act(async () => root.unmount());
 container.remove(); global.fetch = originalFetch;
});

test("expands issuer and card results without changing the page", async () => {
 const originalFetch = global.fetch;
 global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () =>
   Array.from({ length: 8 }, (_, i) => ({ id: `bank-${i}`, name: `Bank Card ${i}`, issuer: `Bank ${i}` })) });
 const container = document.createElement("div"); document.body.append(container);
 const root = createRoot(container);
 await act(async () => root.render(<><header><HeaderBrand /></header><CustomerNav /></>));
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
 container.remove(); global.fetch = originalFetch;
});

test("opens the mobile menu and closes it when search receives focus", async () => {
 const originalFetch = global.fetch;
 global.fetch = jest.fn().mockResolvedValue({ ok: true, json: async () => [] });
 const container = document.createElement("div"); document.body.append(container);
 const root = createRoot(container);
 await act(async () => root.render(<><header><HeaderBrand /></header><CustomerNav /></>));
 const menu = container.querySelector(".header-menu-toggle");
 const nav = container.querySelector("#site-main-navigation");
 await act(async () => menu.click());
 expect(menu.getAttribute("aria-expanded")).toBe("true");
 expect(nav.classList.contains("is-mobile-open")).toBe(true);
 await act(async () => container.querySelector("#nav-card-query").focus());
 expect(menu.getAttribute("aria-expanded")).toBe("false");
 expect(nav.classList.contains("is-mobile-open")).toBe(false);
 await act(async () => root.unmount());
 container.remove(); global.fetch = originalFetch;
});
