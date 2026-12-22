import React, { act } from "react";
import { createRoot } from "react-dom/client";
import CardExplorer, { matchesCategory } from "./CardExplorer";
import { getCard, getCards } from "../api";

jest.mock("../api", () => ({ getCard: jest.fn(), getCards: jest.fn(), trackApplyClick: jest.fn() }));
let mockCardId;
const mockNavigate = jest.fn(to => { window.location.hash = `#${to}`; window.dispatchEvent(new Event("hashchange")); });
jest.mock("react-router-dom", () => ({
  Link: ({ to, children, ...props }) => <a href={to} {...props}>{children}</a>,
  useNavigate: () => mockNavigate,
  useParams: () => ({ cardId: mockCardId }),
}));

global.IS_REACT_ACT_ENVIRONMENT = true;
window.scrollTo = jest.fn();

test("conditional free offers stay out of lifetime-free but remain in low-fee browsing", () => {
  const conditional = { annualFeeAmount: 0, joiningFeeAmount: 0, lifetimeFree: false };
  expect(matchesCategory(conditional, "lifetime-free")).toBe(false);
  expect(matchesCategory(conditional, "low-fee")).toBe(true);
  expect(matchesCategory({ annualFeeAmount: 0 }, "lifetime-free")).toBe(false);
  expect(matchesCategory({ annualFeeAmount: 0, joiningFeeAmount: 0 }, "lifetime-free")).toBe(true);
  expect(matchesCategory({ annualFeeAmount: 0, joiningFeeAmount: 15000 }, "lifetime-free")).toBe(false);
});

const cards = [
  {
    id: "cashback-card", name: "Everyday Cashback", issuer: "Alpha Bank", tagline: "Cashback",
    palette: ["#123456", "#345678"], accent: "#fff", network: "Visa", rating: 4,
    annualFee: "₹999 + GST", joiningFee: "₹999 + GST", rewardLine: "5% online cashback",
    highlights: ["Cashback capped at ₹1,000 monthly.", "Fee waived on eligible spend."],
    bestFor: ["cashback", "online"], creditReq: "good", verifiedOn: "2026-10-09",
    applicationsOpen: true, active: true, applyUrl: "https://example.com/apply",
    sourceUrls: ["https://example.com/terms"], termsNote: "Issuer terms apply.",
    affiliateDisclosureRequired: true,
    editorial: {
      summary: "A focused cashback card for regular online spending.",
      idealFor: ["People who prioritise online cashback."], strengths: ["Strong eligible online earn rate."],
      tradeoffs: ["A monthly cashback cap applies."], verdict: "Worth shortlisting for consistent online use.",
      alternatives: [{ id: "travel-card", name: "Travel Plus", reason: "Compare when travel benefits matter more." }],
    },
  },
  {
    id: "travel-card", name: "Travel Plus", issuer: "Beta Bank", tagline: "Travel",
    palette: ["#111827", "#2563eb"], accent: "#fff", network: "Mastercard", rating: 4,
    annualFee: "₹1,500 + GST", joiningFee: "₹1,500 + GST", rewardLine: "Air miles and lounge access",
    highlights: ["Eight lounge visits each year."], bestFor: ["travel"], creditReq: "excellent",
    verifiedOn: "2026-10-09", applicationsOpen: true, active: true, applyUrl: "https://example.com/travel",
  },
];

function changeInput(input, value) {
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
  setter.call(input, value);
  input.dispatchEvent(new Event("input", { bubbles: true }));
}

describe("CardExplorer", () => {
  let container;
  let root;

  beforeEach(() => {
    mockNavigate.mockImplementation(to => { window.location.hash = `#${to}`; window.dispatchEvent(new Event("hashchange")); });
    mockCardId = undefined;
    window.location.hash = "";
    localStorage.clear();
    getCards.mockResolvedValue(cards);
    getCard.mockImplementation((cardId) => Promise.resolve(cards.find((card) => card.id === cardId)));
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(async () => {
    await act(async () => root.unmount());
    container.remove();
    jest.clearAllMocks();
  });

  test("searches the public catalogue without requiring the quiz", async () => {
    await act(async () => root.render(<CardExplorer />));
    await act(async () => Promise.resolve());
    expect(container.textContent).toContain("2 cards found");
    expect(container.querySelector("main").className).toContain("ciq-container--wide");
    expect(container.querySelector(".xl\\:grid-cols-3")).not.toBeNull();
    const search = container.querySelector('input[aria-label="Search cards"]');
    await act(async () => changeInput(search, "lounge"));
    expect(container.textContent).toContain("1 card found");
    expect(container.textContent).toContain("Travel Plus");
    expect(container.textContent).not.toContain("Everyday Cashback");
  });

  test("handles out-of-order search words and resets a conflicting filter without losing focus", async () => {
    await act(async () => root.render(<CardExplorer />));
    const search = container.querySelector('[aria-label="Search cards"]');
    await act(async () => changeInput(search, "lounge Beta"));
    expect(container.querySelectorAll("article")).toHaveLength(1);
    const category = container.querySelector('[aria-label="Filter by category"]');
    await act(async () => {
      category.value = "cashback";
      category.dispatchEvent(new Event("change", { bubbles: true }));
    });
    expect(container.textContent).toContain("No matching cards");
    expect(container.querySelector('[role="status"]').textContent).toBe("0 cards found");
    const reset = Array.from(container.querySelectorAll("button")).find(item => item.textContent === "Reset filters");
    await act(async () => reset.click());
    expect(document.activeElement).toBe(search);
    expect(search.value).toBe("");
    expect(category.value).toBe("all");
    expect(container.querySelectorAll("article")).toHaveLength(2);
  });

  test.each(["#/cards", "#/cards?mode=compare"])("retries a failed catalogue request on %s", async hash => {
    window.location.hash = hash;
    getCards.mockRejectedValueOnce(new Error("offline"));
    await act(async () => root.render(<CardExplorer />));
    const retry = container.querySelector('[role="alert"] button');
    expect(retry.textContent).toBe("Try again");
    await act(async () => retry.click());
    expect(container.querySelector('[role="alert"]')).toBeNull();
    expect(getCards).toHaveBeenCalledTimes(2);
  });

  test("removes stale saved cards and allows removing a current card from the tray", async () => {
    localStorage.setItem("ciq_compare_cards", JSON.stringify(["missing", "cashback-card", "cashback-card"]));
    localStorage.setItem("ciq_owned_card", "cashback-card");
    await act(async () => root.render(<CardExplorer />));
    expect(JSON.parse(localStorage.getItem("ciq_compare_cards"))).toEqual(["cashback-card"]);
    const remove = container.querySelector('aside [aria-label="Remove Everyday Cashback from comparison"]');
    await act(async () => remove.click());
    expect(container.querySelector('[aria-label="Comparison tray"]')).toBeNull();
    expect(localStorage.getItem("ciq_owned_card")).toBe("cashback-card");
    expect(localStorage.getItem("ciq_compare_cards")).toBe("[]");
  });

  test("a shared comparison takes precedence over a different saved card", async () => {
    getCards.mockResolvedValueOnce([...cards, { ...cards[0], id: "saved", name: "Saved card" }]);
    localStorage.setItem("ciq_owned_card", "saved");
    window.location.hash = "#/cards?compare=cashback-card,travel-card";
    await act(async () => root.render(<CardExplorer />));
    expect(container.querySelector('[aria-label="Cards selected for comparison"]').textContent).not.toContain("Saved card");
    expect(getCard).not.toHaveBeenCalledWith("saved");
    expect(localStorage.getItem("ciq_owned_card")).toBe("saved");
  });

  test("offers all matching cards, supports keyboard selection and recovers from blocked clipboard access", async () => {
    getCards.mockResolvedValueOnce([...cards, ...Array.from({ length: 9 }, (_, n) => ({ ...cards[0], id: `extra-${n}`, name: `Extra ${n}` }))]);
    window.location.hash = "#/cards?mode=compare";
    Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: jest.fn().mockRejectedValue(new Error("blocked")) } });
    await act(async () => root.render(<CardExplorer />));
    const input = container.querySelector('input[aria-label="Find a card to compare"]');
    await act(async () => changeInput(input, "Alpha"));
    expect(container.querySelectorAll('button[aria-label$="to comparison"]')).toHaveLength(8);
    const more = Array.from(container.querySelectorAll("button")).find(item => item.textContent === "Show more matches");
    await act(async () => more.click());
    expect(container.querySelectorAll('button[aria-label$="to comparison"]')).toHaveLength(10);
    for (const name of ["Alpha Everyday", "Travel Plus"]) {
      await act(async () => changeInput(input, name));
      await act(async () => input.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", bubbles: true })));
      expect(input.value).toBe("");
    }
    const share = container.querySelector('button[aria-label="Share comparison"]');
    await act(async () => share.click());
    expect(container.querySelector('input[readonly]').value).toContain("#/cards?compare=cashback-card,travel-card");
  });

  test("opens the detail view as a modal, handles a failed request and releases scroll on exit", async () => {
    mockCardId = "cashback-card";
    getCard.mockRejectedValueOnce(new Error("offline"));
    await act(async () => root.render(<CardExplorer />));
    expect(document.body.style.overflow).toBe("hidden");
    expect(container.querySelector("dialog").textContent).toContain("Card details unavailable");
    await act(async () => container.querySelector('dialog [role="alert"] button').click());
    expect(container.querySelector("dialog").textContent).toContain("Everyday Cashback");
    await act(async () => container.querySelector("dialog").dispatchEvent(new Event("cancel")));
    expect(mockNavigate).toHaveBeenCalledWith("/cards");
    mockCardId = undefined;
    await act(async () => root.render(<CardExplorer />));
    expect(document.body.style.overflow).toBe("");
  });

  test("supports a direct link to complete card details", async () => {
    mockCardId = "cashback-card";
    await act(async () => root.render(<CardExplorer />));
    await act(async () => Promise.resolve());
    expect(container.textContent).toContain("Everything we know about this card");
    expect(container.textContent).toContain("Cashback capped at ₹1,000 monthly.");
    expect(container.textContent).toContain("Official source 1");
    expect(container.textContent).toContain("may earn a commission");
    expect(container.textContent).toContain("A focused cashback card for regular online spending.");
    expect(container.textContent).toContain("Think twice if");
    expect(container.textContent).toContain("A monthly cashback cap applies.");
    expect(container.textContent).toContain("Compare before deciding");
    expect(container.textContent).toContain("Eligibility checklist");
    expect(container.textContent).toContain("not an approval prediction");
    const analysis = Array.from(container.querySelectorAll("summary")).find((item) => item.textContent === "More analysis and alternatives");
    const apply = Array.from(container.querySelectorAll("button")).find((item) => item.textContent.includes("Check eligibility on Alpha Bank"));
    expect(apply.compareDocumentPosition(analysis) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  test("filters by category and compares any two selected cards", async () => {
    await act(async () => root.render(<CardExplorer />));
    await act(async () => Promise.resolve());
    const cashback = Array.from(container.querySelectorAll("button")).find((item) => item.textContent === "Cashback");
    await act(async () => cashback.click());
    expect(container.textContent).toContain("Everyday Cashback");
    expect(container.textContent).not.toContain("Travel Plus");
    const allCards = Array.from(container.querySelectorAll("button")).find((item) => item.textContent === "All cards");
    await act(async () => allCards.click());
    const addButtons = Array.from(container.querySelectorAll("button")).filter((item) => item.textContent.includes("Add to compare"));
    await act(async () => { addButtons[0].click(); addButtons[1].click(); });
    expect(container.textContent).toContain("Compare 2 of 3 cards");
    const compare = Array.from(container.querySelectorAll("button")).find((item) => item.textContent === "Compare");
    await act(async () => compare.click());
    expect(mockNavigate).toHaveBeenCalledWith("/cards?mode=compare&view=results");
    expect(container.textContent).toContain("Compare cards");
    expect(container.textContent).toContain("Change cards");
    expect(container.textContent).not.toContain("Browse by category");
    expect(container.querySelector('[aria-label="Cards selected for comparison"]')).toBeNull();
    expect(getCard).toHaveBeenCalledWith("cashback-card");
    expect(container.textContent).toContain("Everyday Cashback");
    expect(container.textContent).toContain("Travel Plus");
    const changeCards = Array.from(container.querySelectorAll("button")).find(item => item.textContent === "Change cards");
    await act(async () => changeCards.click());
    expect(container.querySelector('[aria-label="Cards selected for comparison"]')).not.toBeNull();
  });

  test("lets a customer mark an existing card before comparing alternatives", async () => {
    await act(async () => root.render(<CardExplorer />));
    await act(async () => Promise.resolve());
    const ownedButtons = Array.from(container.querySelectorAll("button")).filter((item) => item.textContent === "I have this card");
    await act(async () => ownedButtons[0].click());
    expect(localStorage.getItem("ciq_owned_card")).toBe("cashback-card");
    expect(container.textContent).toContain("This is my card");
    expect(container.textContent).toContain("Compare with your card");
    expect(container.textContent).toContain("Your card: Everyday Cashback");
  });

  test("opens an indexable comparison deep link with both cards selected", async () => {
    window.location.hash = "#/cards?compare=cashback-card,travel-card";
    await act(async () => root.render(<CardExplorer />));
    await act(async () => Promise.resolve());
    expect(container.textContent).toContain("Compare cards");
    expect(getCard).toHaveBeenCalledWith("cashback-card");
    expect(getCard).toHaveBeenCalledWith("travel-card");
    expect(container.textContent).toContain("Everyday Cashback");
    expect(container.textContent).toContain("Travel Plus");
  });

  test("creates a recoverable comparison link", async () => {
    window.location.hash = "#/cards?compare=cashback-card,travel-card";
    Object.defineProperty(navigator, "clipboard", { configurable: true, value: { writeText: jest.fn().mockResolvedValue() } });
    await act(async () => root.render(<CardExplorer />)); await act(async () => Promise.resolve());
    const share = container.querySelector('button[aria-label="Share comparison"]');
    await act(async () => share.click());
    expect(navigator.clipboard.writeText).toHaveBeenCalledWith(expect.stringContaining("#/cards?compare=cashback-card,travel-card"));
  });
  test("comparison mode is distinct and reacts to menu navigation", async () => {
    await act(async () => root.render(<CardExplorer />));
    expect(container.textContent).toContain("Browse by category");
    await act(async () => { window.location.hash = "#/cards?mode=compare"; window.dispatchEvent(new Event("hashchange")); });
    expect(container.textContent).toContain("Which card comes out ahead?");
    expect(container.textContent).not.toContain("Browse by category");
    expect(container.querySelector('input[aria-label="Find a card to compare"]')).not.toBeNull();
    await act(async () => { window.location.hash = "#/cards"; window.dispatchEvent(new Event("hashchange")); });
    expect(container.textContent).toContain("Browse by category");
  });

});

test("distinguishes benefit categories from exclusions and partial words", () => {
  const card = { name: "Everyday", rewardLine: "5% cashback on eligible online purchases",
    highlights: ["No cashback on fuel, railways or utilities. Check current terms."] };
  for (const category of ["fuel", "utilities", "railway", "rent"]) {
    expect(matchesCategory(card, category)).toBe(false);
  }
  expect(matchesCategory(card, "cashback")).toBe(true);
  expect(matchesCategory({ highlights: ["Rent is excluded."] }, "rent")).toBe(true);
  expect(matchesCategory({ highlights: ["Extra points on eligible fuel purchases."] }, "fuel")).toBe(true);
});
