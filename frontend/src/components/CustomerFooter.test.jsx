import React, { act } from "react";
import { createRoot } from "react-dom/client";
import CustomerFooter from "./CustomerFooter";
import { getSiteContent } from "../api";

let mockPathname = "/";
let mockSearch = "";
jest.mock("react-router-dom", () => ({
  Link: ({ to, children, ...props }) => <a href={to} {...props}>{children}</a>,
  useLocation: () => ({ pathname: mockPathname, search: mockSearch }),
}));
jest.mock("./Logo", () => () => <div>FindMyBest.cards</div>);
jest.mock("../api", () => ({ getSiteContent: jest.fn() }));
global.IS_REACT_ACT_ENVIRONMENT = true;

test("exposes customer discovery, comparison, support and disclosure links", async () => {
  mockPathname = "/";
  getSiteContent.mockRejectedValue(new Error("offline"));
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<CustomerFooter />));
  const links = Array.from(container.querySelectorAll("a")).map((link) => link.textContent);
  expect(links).toEqual(expect.arrayContaining(["Browse all cards", "Card comparisons", "Credit card guides", "Close a card", "Invite-only cards", "Annual value calculator", "Reward & Transfer Calculator", "My Wallet Picker", "Methodology & how we make money"]));
  expect(container.querySelector('a[href="/reward-calculator/"]')?.textContent).toBe("Reward & Transfer Calculator");
  for (const path of ["/", "/quiz/", "/catalog/", "/compare/", "/calculator/", "/reward-calculator/", "/mcc-checker/", "/wallet-picker/", "/lounge-checker/", "/alerts/", "/help/issuers/"]) {
    expect(container.querySelector(`a[href="${path}"]`)).not.toBeNull();
  }
  expect(container.querySelector('a[href="/#/"]')).toBeNull();
  expect(container.querySelector('a[href="/#/calculator/"]')).toBeNull();
  expect(container.querySelector('a[href="/#/lounge-checker/"]')).toBeNull();
  expect(container.querySelector('a[href="/#/alerts"]')).toBeNull();
  expect(container.querySelector('a[href="/#/help/issuers"]')).toBeNull();
  expect(container.textContent).not.toContain("may earn a commission");
  await act(async () => root.unmount());
});

test("does not show the customer footer inside admin", async () => {
  mockPathname = "/admin";
  getSiteContent.mockRejectedValue(new Error("offline"));
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<CustomerFooter />));
  expect(container.querySelector("footer")).toBeNull();
  await act(async () => root.unmount());
});

test("embedded wallet picker does not request personalized footer content", async () => {
  mockPathname = "/wallet-picker";
  mockSearch = "?embedded=1";
  getSiteContent.mockClear();
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<CustomerFooter />));
  expect(getSiteContent).not.toHaveBeenCalled();
  expect(container.querySelector("footer")).toBeNull();
  await act(async () => root.unmount());
  mockSearch = "";
});

test("does not prefix the public path twice for stored static links", async () => {
  mockPathname = "/";
  process.env.PUBLIC_URL = "/app";
  getSiteContent.mockResolvedValue({
    footer_groups: [{ title: "Research", links: [{ label: "Guides", url: "/app/guides/" }] }],
  });
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<CustomerFooter />));
  expect(container.querySelector('a[href="/app/guides/"]')).not.toBeNull();
  expect(container.querySelector('a[href="/app/app/guides/"]')).toBeNull();
  await act(async () => root.unmount());
  delete process.env.PUBLIC_URL;
});

test("shows the shared footer on customer review pages", async () => {
  mockPathname = "/review/example-invitation";
  getSiteContent.mockRejectedValue(new Error("offline"));
  const container = document.createElement("div");
  const root = createRoot(container);
  await act(async () => root.render(<CustomerFooter />));
  expect(container.querySelector('footer[aria-label="Site footer"]')).not.toBeNull();
  expect(container.querySelector('a[aria-label="FindMyBest.cards home"]').getAttribute("href")).toBe("/");
  expect(container.querySelectorAll("footer section")).toHaveLength(4);
  await act(async () => root.unmount());
});
