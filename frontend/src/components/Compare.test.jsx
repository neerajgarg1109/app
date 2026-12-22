import React, { act } from "react";
import { createRoot } from "react-dom/client";
import Compare from "./Compare";

global.IS_REACT_ACT_ENVIRONMENT = true;

test("comparison headings show each card's real artwork", async () => {
  const container = document.createElement("div");
  const root = createRoot(container);
  const cards = [
    { id: "one", name: "First card", issuer: "Bank One", imageUrl: "/cards/one.webp" },
    { id: "two", name: "Second card", issuer: "Bank Two", imageUrl: "/cards/two.webp" },
  ];
  await act(async () => root.render(<Compare cards={cards} onClose={() => {}} />));
  expect([...container.querySelectorAll("img")].map(image => image.getAttribute("src"))).toEqual(["/cards/one.webp", "/cards/two.webp"]);
  await act(async () => root.unmount());
});

test("keeps row and column labels available in an inline comparison and provides a keyboard scroll target", async () => {
  const container = document.createElement("div");
  const root = createRoot(container);
  const cards = ["First", "Second", "Third"].map((name, i) => ({ id: name, name, imageUrl: `/cards/${name}.webp`, annualFee: `₹${100 * i}` }));
  await act(async () => root.render(<Compare cards={cards} inline showHeading={false} />));
  expect(container.querySelector("dialog")).toBeNull();
  expect(container.querySelector('[role="region"]').tabIndex).toBe(0);
  expect([...container.querySelectorAll('th[scope="col"]')].map(el => el.textContent)).toEqual(["Feature", "First", "Second", "Third"]);
  const annual = [...container.querySelectorAll('th[scope="row"]')].find(th => th.textContent === "Annual fee");
  expect([...annual.closest("tr").querySelectorAll("td")].map(el => el.textContent)).toEqual(["₹0", "₹100", "₹200"]);
  const region = container.querySelector('[role="region"]');
  Object.defineProperty(region, "scrollWidth", { value: 480 });
  Object.defineProperty(region, "clientWidth", { value: 320 });
  await act(async () => root.render(<Compare cards={cards.slice(0, 2)} inline showHeading={false} />));
  expect(container.textContent).toContain("Scroll sideways to compare all 2 cards.");
  await act(async () => root.unmount());
});
