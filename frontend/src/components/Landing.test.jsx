import React, { act } from "react";
import { createRoot } from "react-dom/client";
import Landing from "./Landing";
import { getCards, getCardUpdates, getResult, getSiteContent } from "../api";

jest.mock("../api", () => ({ getCards: jest.fn(), getCardUpdates: jest.fn(), getResult: jest.fn(), getSiteContent: jest.fn() }));
jest.mock("react-router-dom", () => ({ Link: ({ to, children, ...props }) => <a href={to} {...props}>{children}</a> }));
global.IS_REACT_ACT_ENVIRONMENT = true;

test("presents the commercial proposition with transparent trust links", async () => {
  getResult.mockResolvedValue({ scored: [] });
  getCardUpdates.mockResolvedValue({ updates: [] });
  getSiteContent.mockResolvedValue({ featured_cards: [] });
  getCards.mockResolvedValue([
    { issuer: "Bank A", verifiedOn: "2026-09-10" },
    { issuer: "Bank B", verifiedOn: "2026-10-17" },
  ]);
  const container = document.createElement("div");
  const root = createRoot(container);
  const onStart = jest.fn();
  await act(async () => root.render(<Landing onStart={onStart} />));
  await act(async () => Promise.resolve());
  expect(container.querySelectorAll("main")).toHaveLength(1);
  const hero = container.querySelector("main section");
  await act(async () => hero.querySelector("button").click());
  expect(onStart).toHaveBeenCalledTimes(1);
  expect(hero.querySelector("a").getAttribute("href")).toBe("/compare/");
  expect(container.querySelector("header a").getAttribute("href")).toBe("/");
  expect(container.textContent).toContain("Check fees, MITC exclusions");
  expect(container.textContent).toContain("Clear comparisons. Honest trade-offs. Built around you.");
  expect(container.textContent).not.toContain("Independent.");
  expect(container.textContent).not.toContain("Evidence-led");
  expect(container.textContent).not.toContain("How FindMyBest.cards makes money");
  expect(container.textContent).not.toContain("confident recommendation");
  expect(container.textContent).toContain("2 Indian credit cards across 2 banks and issuers");
  expect(container.textContent).toContain("No Sponsored Rankings");
  expect(container.textContent).toContain("What would you like to do?");
  expect(container.textContent).toContain("Head-to-Head Comparisons");
  expect(container.textContent).toContain("The Rupee Calculator");
  expect(container.textContent).toContain("Read credit card guides");
  expect(container.textContent).not.toContain("More FindMyBest.cards tools");
  expect(container.textContent).not.toContain("Close a card");
  expect(container.textContent).not.toContain("Invite-only cards");
  expect(container.textContent).toContain("Compare Cards");
  expect(container.textContent).toContain("Guides & News");
  const topicLinks = Array.from(container.querySelectorAll('a[href]')).map((link) => link.getAttribute("href"));
  expect(topicLinks).toContain("/categories/cashback/");
  expect(topicLinks).toContain("/lounges/");
  expect(topicLinks).toContain("/categories/online-shopping/");
  expect(topicLinks).toContain("/compare/");
  expect(topicLinks).toContain("/calculator/");
  expect(topicLinks).toContain("/reward-calculator/");
  expect(topicLinks).toContain("/lounge-checker/");
  expect(topicLinks).toContain("/methodology/");
  const expectedStaticIntents = [
    ["Search cards", "/catalog/"],
    ["New card launches", "/guides/news/"],
    ["The Rupee Calculator", "/calculator/"],
    ["Wallet Optimizer", "/wallet-picker/"],
    ["Reward & transfer partner calculator", "/reward-calculator/"],
    ["Check a merchant category code", "/mcc-checker/"],
    ["Lounge access & spend checker", "/lounge-checker/"],
    ["Explore restricted-access cards", "/guides/invite-only-credit-cards/"],
    ["Browse by issuer", "/catalog/#issuers"],
    ["Issuer help & card closure", "/help/issuers/"],
    ["Track card changes", "/alerts/"],
  ];
  for (const [label, path] of expectedStaticIntents) {
    const link = Array.from(container.querySelectorAll("a[href]")).find((item) => item.textContent.includes(label));
    expect(link?.getAttribute("href")).toBe(`${process.env.PUBLIC_URL || ""}${path}`);
  }
  expect(container.textContent.match(/Find my best card/g)).toHaveLength(1);
  expect(container.textContent).not.toContain("Search and explore all cards");
  const closureLink = Array.from(container.querySelectorAll("a")).find((link) => link.textContent === "Close a card");
  expect(closureLink).toBeUndefined();
  const guides = Array.from(container.querySelectorAll("a")).find((link) => link.textContent.includes("credit card guides"));
  expect(guides.getAttribute("href")).toContain("/guides/");
  expect(container.querySelector("header").className).toContain("ciq-container--wide");
  expect(container.querySelector("h1").className).toContain("lg:text-6xl");
  expect(container.querySelector(".lg\\:grid-cols-3")).not.toBeNull();
  const choices = Array.from(container.querySelectorAll("section")).find((section) => section.textContent.includes("Start with what you need"));
  expect(choices.querySelectorAll('a[href="/wallet-picker/"]')).toHaveLength(1);
  await act(async () => root.unmount());
});

test("refreshes a saved result label instead of showing a cached card name", async () => {
  getCardUpdates.mockResolvedValue({ updates: [] });
  getSiteContent.mockResolvedValue({ featured_cards: [] });
  getCards.mockResolvedValue([]);
  getResult.mockResolvedValue({ scored: [{ card: { name: "Current Card Name" } }] });
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<Landing onStart={jest.fn()} savedResult={{ resultId: "saved-1", cardName: "Old Card Name" }} />));
  await act(async () => Promise.resolve());
  expect(getResult).toHaveBeenCalledWith("saved-1");
  expect(container.textContent).toContain("Open saved result · Current Card Name");
  expect(container.textContent).not.toContain("Old Card Name");
  await act(async () => root.unmount());
});
