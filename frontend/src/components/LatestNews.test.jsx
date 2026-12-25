import React, { act } from "react";
import { createRoot } from "react-dom/client";
import LatestNews from "./LatestNews";
import CARD_NEWS from "../data/cardNews.json";

global.IS_REACT_ACT_ENVIRONMENT = true;

test("shows the featured sourced update with an archive link", async () => {
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<LatestNews items={CARD_NEWS} />));
  expect(container.textContent).toContain("News & rule updates");
  expect(container.textContent).toContain("HDFC shifts UPI RuPay rewards to pharmacy");
  expect(container.textContent).toContain("Effective 1 Jan 2027");
  expect(container.textContent).not.toContain("HDFC launches PIXEL Times entertainment card");
  expect(container.textContent).not.toContain("Axis Vistara card spending ends after 15 Dec");
  expect(container.textContent).not.toContain("SBI Card’s new transport and fuel fees take effect");
  expect(container.textContent).not.toContain("RBL restores rewards on eligible utility and rent spends");
  expect(container.textContent).not.toContain("HDFC BizBlack revises tax rewards and 5X spend rules");
  expect(container.textContent).not.toContain("ICICI raises most card replacement fees from 11 Dec");
  expect(container.textContent).not.toContain("Tata Neu HDFC cardholders must claim spend-earned NeuCoins");
  expect(container.textContent).not.toContain("ICICI shares details of 1838 Reserve");
  expect(CARD_NEWS.some((item) => item.id === "icici-card-replacement-fee-dec-2026")).toBe(true);
  expect(CARD_NEWS.some((item) => item.id === "hdfc-bizblack-changes-dec-2026")).toBe(true);
  expect(container.querySelectorAll(".ciq-news-article")).toHaveLength(1);
  expect(container.querySelector('a[href="/guides/news/"]').textContent).toContain("All updates");
  expect(container.textContent).not.toContain("Currently listed by ICICI Bank; invitation required");
  expect(container.textContent).not.toContain("Apply now");
  expect(container.textContent).not.toContain("Coming soon");
  expect(container.textContent).not.toContain("hi@findmybest.cards");
  const source = container.querySelector(".ciq-news-article h3 a");
  const featured = CARD_NEWS.find((item) => item.featured);
  expect(source.getAttribute("href")).toBe(featured.sourceUrl);
  expect(source.getAttribute("rel")).toContain("noopener");
  expect(container.querySelector("time").getAttribute("datetime")).toBe(featured.verifiedOn);
  await act(async () => root.unmount());
});

test("removes launched and withdrawn announcements from current news", async () => {
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<LatestNews items={[
    { ...CARD_NEWS[0], id: "launched", status: "launched" },
    { ...CARD_NEWS[0], id: "withdrawn", active: false },
  ]} />));
  expect(container.textContent).toBe("");
  await act(async () => root.unmount());
});
