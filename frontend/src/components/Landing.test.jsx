import React, { act } from "react";
import { createRoot } from "react-dom/client";
import Landing from "./Landing";
import { getResult } from "../api";

jest.mock("../api", () => ({ getResult: jest.fn() }));
jest.mock("react-router-dom", () => ({ Link: ({ to, children, ...props }) => <a href={to} {...props}>{children}</a> }));
global.IS_REACT_ACT_ENVIRONMENT = true;

test("renders the minimal homepage mockup while keeping the original header and main menu", async () => {
  getResult.mockResolvedValue({ scored: [] });
  const container = document.createElement("div");
  const root = createRoot(container);
  const onStart = jest.fn();
  await act(async () => root.render(<Landing onStart={onStart} />));

  expect(container.querySelectorAll("main")).toHaveLength(1);
  expect(container.querySelector("header").className).toContain("ciq-container--wide");
  expect(container.querySelector("header a").getAttribute("href")).toBe("/");
  expect(container.querySelector("header [role='search']")).not.toBeNull();
  expect(container.querySelector('nav[aria-label="Main navigation"]')).not.toBeNull();

  const hero = container.querySelector("main section");
  expect(hero.querySelector("h1").textContent).toBe("Compare Indian credit cards. Stop leaving rewards behind.");
  expect(hero.textContent).toContain("The right card for how you spend. No sponsored rankings.");
  expect(hero.textContent).toContain("Free tools, no login required");
  expect(hero.textContent).toContain("MCC & QR Checker");
  expect(hero.textContent).toContain("Lounge Checker");
  expect(hero.textContent).not.toContain("Yours, not sponsored.");

  await act(async () => hero.querySelector("button").click());
  expect(onStart).toHaveBeenCalledTimes(1);
  expect(hero.querySelector("a").getAttribute("href")).toBe("/catalog/");

  const hrefs = Array.from(container.querySelectorAll("main a[href]")).map((link) => link.getAttribute("href"));
  expect(hrefs).toEqual([
    "/catalog/",
    "/mcc-checker/",
    "/lounge-checker/",
    "/wallet-picker/",
    "/calculator/",
    "/reward-calculator/",
    "/alerts/",
    "/guides/best-cashback-credit-cards-india/",
    "/categories/travel/",
    "/categories/online-shopping/",
    "/guides/best-lifetime-free-credit-cards-india/",
    "/catalog/#categories",
    "/compare/sbi-cashback-vs-hdfc-millennia/",
    "/compare/hdfc-infinia-vs-axis-magnus/",
    "/compare/amazon-pay-icici-vs-flipkart-axis/",
    "/compare/",
    "/guides/news/hdfc-pixel-times-launch-dec-2026/",
    "/guides/news/icici-1838-reserve-announcement/",
    "/guides/news/axis-atlas-magnus-terms-revised-2027/",
    "/guides/news/axis-vistara-spending-discontinued-dec-2026/",
    "/guides/news/",
    "/guides/india-credit-card-changes-2026-2027/",
    "/methodology/",
    "/guides/news/",
  ]);

  expect(container.textContent).toContain("What matters to you?");
  expect(container.textContent).toContain("Side by side. No guesswork.");
  expect(container.textContent).toContain("Latest launches & rule updates.");
  expect(container.textContent).toContain("New launches");
  expect(container.textContent).toContain("News & rule updates");
  expect(container.textContent).toContain("Numbers you can check.");
  expect(container.textContent).toContain("Commissions don’t affect rankings.");
  expect(container.textContent).not.toContain("What would you like to do?");
  expect(container.textContent).not.toContain("Explore popular cards and comparisons");

  await act(async () => root.unmount());
});

test("supports resuming an in-progress quiz and refreshing a saved result label", async () => {
  getResult.mockResolvedValue({ scored: [{ card: { name: "Current Card Name" } }] });
  const container = document.createElement("div");
  const root = createRoot(container);
  const onResume = jest.fn();
  await act(async () => root.render(
    <Landing
      onStart={jest.fn()}
      onResume={onResume}
      resumeStep={3}
      savedResult={{ resultId: "saved-1", cardName: "Old Card Name" }}
    />
  ));
  await act(async () => Promise.resolve());

  expect(container.textContent).toContain("Resume where you left off · Question 3");
  expect(container.textContent).toContain("Start a new questionnaire");
  expect(getResult).toHaveBeenCalledWith("saved-1");
  expect(container.textContent).toContain("Open saved result · Current Card Name");
  expect(container.textContent).not.toContain("Old Card Name");

  await act(async () => {
    Array.from(container.querySelectorAll("button"))
      .find((btn) => btn.textContent.includes("Resume where you left off"))
      .click();
  });
  expect(onResume).toHaveBeenCalledTimes(1);

  await act(async () => root.unmount());
});
