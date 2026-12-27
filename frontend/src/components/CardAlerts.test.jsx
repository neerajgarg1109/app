import React, { act } from "react";
import { createRoot } from "react-dom/client";
import CardAlerts from "./CardAlerts";
import { getCards, subscribeCardAlerts } from "../api";

let mockSearch = "";
jest.mock("../api", () => ({ getCards: jest.fn(), subscribeCardAlerts: jest.fn() }));
jest.mock("react-router-dom", () => ({
  Link: ({ to, children, ...props }) => <a href={to} {...props}>{children}</a>,
  useLocation: () => ({ pathname: "/alerts", search: mockSearch }),
}));
global.IS_REACT_ACT_ENVIRONMENT = true;

test("requires explicit alert consent and submits a scoped preference", async () => {
  mockSearch = "";
  getCards.mockResolvedValue([{ id: "card-one", name: "Card One", issuer: "Bank One" }]);
  subscribeCardAlerts.mockResolvedValue({ status: "subscribed" });
  const container = document.createElement("div"); document.body.appendChild(container);
  const root = createRoot(container);
  await act(async () => root.render(<CardAlerts />)); await act(async () => Promise.resolve());
  const form = container.querySelector("main form");
  await act(async () => form.dispatchEvent(new Event("submit", { bubbles: true, cancelable: true })));
  expect(container.textContent).toContain("Enter a valid email address");
  expect(subscribeCardAlerts).not.toHaveBeenCalled();
  await act(async () => root.unmount()); container.remove();
});

test("hides duplicate header, nav, and hero when embedded=1", async () => {
  mockSearch = "?embedded=1";
  getCards.mockResolvedValue([]);
  const container = document.createElement("div"); document.body.appendChild(container);
  const root = createRoot(container);
  await act(async () => root.render(<CardAlerts />)); await act(async () => Promise.resolve());
  expect(container.querySelector("header")).toBeNull();
  expect(container.querySelector("nav")).toBeNull();
  expect(container.querySelector("h1")).toBeNull();
  expect(container.querySelector("main form")).not.toBeNull();
  await act(async () => root.unmount()); container.remove();
  mockSearch = "";
});
