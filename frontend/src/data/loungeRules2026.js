// Rules are intentionally explicit: unknown issuer conditions stay unknown.
export const LOUNGE_RULES_2026 = [
  {
    cardId: "axis-axis-bank-ace-credit-card", issuer: "Axis Bank", domestic: { eligible: true, visits: "4 per calendar year", spend: { type: "required", amount: 50000, window: "previous_three_calendar_months" }, access: "Card swipe at participating lounges" }, international: { eligible: null },
    guestNotes: "Complimentary entry is for the eligible cardholder; guest access may be chargeable.", settlementNote: "Axis counts settled billed transactions in the previous three calendar months; settlement can take up to five working days.", newCardWaiver: "Spend test is waived in the issuance month and following three calendar months.",
    sources: ["https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-airport-lounge-access-program.pdf", "https://www.axis.bank.in/cards/credit-card/axis-bank-ace-credit-card"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "axis-axis-bank-atlas-credit-card", issuer: "Axis Bank", domestic: { eligible: true, visits: "See card-specific quota", spend: { type: "none" }, access: "Card swipe at participating lounges" }, international: { eligible: null },
    guestNotes: "Quota and lounge list depend on current ATLAS terms.", settlementNote: "Axis lists ATLAS among cards exempt from the domestic spend test.", sources: ["https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-airport-lounge-access-program.pdf"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "axis-axis-bank-magnus-credit-card", issuer: "Axis Bank", domestic: { eligible: true, visits: "Unlimited, subject to programme limits", spend: { type: "required", amount: 50000, window: "previous_three_calendar_months" }, access: "Card swipe at participating lounges" }, international: { eligible: true, visits: "Unlimited Priority Pass visits; 4 guest visits per card anniversary year", spend: { type: "none" }, access: "Priority Pass" },
    guestNotes: "Axis notes lounge capacity and programme quota controls; international Priority Pass includes 4 guest visits per card anniversary year. Confirm the current lounge list.", settlementNote: "Updated to match the 12 Dec 2026 catalog record: ₹50,000 eligible spend in the previous 3 calendar months; confirm any Burgundy or variant exemptions with Axis.", newCardWaiver: "Newly issued cards receive an initial waiver.", sources: ["https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-airport-lounge-access-program.pdf"], verifiedOn: "2026-12-12"
  },
  {
    cardId: "axis-axis-horizon-credit-card", issuer: "Axis Bank", domestic: { eligible: true, visits: "6 per calendar quarter on Mastercard World; 8 per calendar quarter on Visa Signature", spend: { type: "none" }, access: "Card swipe at participating lounges" }, international: { eligible: null },
    guestNotes: "Quota varies by card network; Bengaluru T1 lounge exception applies to Horizon.", settlementNote: "Axis lists HORIZON among cards exempt from the domestic spend test.", sources: ["https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-airport-lounge-access-program.pdf"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "axis-flipkart-axisbank-credit-card", issuer: "Axis Bank", domestic: { eligible: false }, international: { eligible: null },
    guestNotes: "Axis says complimentary domestic lounge access ended 20 June 2025.", sources: ["https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-airport-lounge-access-program.pdf"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "axis-airtel-axis-bank-credit-card", issuer: "Axis Bank", domestic: { eligible: false }, international: { eligible: null },
    guestNotes: "Axis says complimentary domestic lounge access ended 12 April 2026.", sources: ["https://www.axis.bank.in/docs/default-source/default-document-library/axis-bank-airport-lounge-access-program.pdf"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "icici-coral-credit-card", issuer: "ICICI Bank", domestic: { eligible: true, visits: "1 per quarter", spend: { type: "verify", amount: null, window: "previous_calendar_quarter" }, access: "Issuer lounge programme; participating lounge validation required" }, international: { eligible: null },
    guestNotes: "Public ICICI campaign pages show conflicting previous-quarter spend thresholds (₹35,000 and ₹75,000); verify the current criterion for your card before travel.", settlementNote: "Do not treat this rule as unlocked until ICICI confirms the applicable threshold.", sources: ["https://campaigns.icicibank.com/credit-card/coralCreditCard/index.html", "https://campaigns.icicibank.com/credit-card/empaneledCompanies/coralCreditCard/index.html"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "sbi-tata-neu-infinity-sbi-card", issuer: "SBI Card", domestic: { eligible: true, visits: "8 per year (2 per quarter)", spend: { type: "required", amount: 75000, window: "previous_calendar_quarter" }, access: "Card swipe at participating lounges" }, international: { eligible: true, visits: "4 per year (1 per quarter)", spend: { type: "none" }, access: "Priority Pass; primary cardholder" },
    guestNotes: "Domestic lounge spend test applies to primary cardholder. International visits require Priority Pass; guests are chargeable.", settlementNote: "Eligible billed spend from the previous calendar quarter; access eligibility is applied from the seventh day of the new quarter.", newCardWaiver: "SBI says the domestic spend test is waived for the issuance month and card-issuance calendar quarter.",
    sources: ["https://www.sbicard.com/en/personal/credit-cards/tata-neu-infinity-sbi-card.html", "https://www.sbicard.com/sbi-card-en/assets/docs/pdf/Tata-neu-infinty-tnc.pdf"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "sbi-tata-neu-plus-sbi-card", issuer: "SBI Card", domestic: { eligible: true, visits: "4 per year (1 per quarter)", spend: { type: "required", amount: 50000, window: "previous_calendar_quarter" }, access: "Card swipe at participating lounges" }, international: { eligible: false },
    guestNotes: "Domestic lounge visits are for the primary cardholder; guests/add-on access may be chargeable.", settlementNote: "Eligible billed spend from the previous calendar quarter; new-card waivers and network conditions may apply.", newCardWaiver: "SBI says the domestic spend test is waived for the issuance month and card-issuance calendar quarter.",
    sources: ["https://www.sbicard.com/en/personal/sbi-credit-card.page", "https://www.sbicard.com/sbi-card-en/assets/docs/pdf/ekit-tncs/Tata-Neu-Plus-Booklet.pdf"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "kotak-white-reserve-credit-card", issuer: "Kotak Mahindra Bank", domestic: { eligible: true, visits: "Check card-specific programme quota", spend: { type: "verify", amount: null, window: "unknown" }, access: "Card swipe / programme validation" }, international: { eligible: true, visits: "Check card-specific programme quota", spend: { type: "verify", amount: null, window: "unknown" }, access: "Priority Pass / programme access" },
    guestNotes: "Catalogued as global lounge access for primary and eligible add-on cardholders; confirm current quota, guest charges and spend terms with Kotak.", settlementNote: "The checked Kotak lounge terms list White Reserve for international access but do not state a universal threshold for this variant.", sources: ["https://www.kotak.com/content/dam/Kotak/gsfcfiles/credit-cards/lounge-access-tnc.pdf"], verifiedOn: "2026-12-11"
  },
  {
    cardId: "kotak-white-credit-card", issuer: "Kotak Mahindra Bank", domestic: { eligible: true, visits: "Up to 8 per year", spend: { type: "verify", amount: null, window: "unknown" }, access: "Card swipe / programme validation" }, international: { eligible: true, visits: "Up to 4 per year", spend: { type: "verify", amount: null, window: "unknown" }, access: "Priority Pass / programme access" },
    guestNotes: "The site catalogue lists quarterly and programme conditions; exact threshold and guest rules require issuer confirmation.", settlementNote: "Do not infer a universal Kotak spend threshold from terms that name other card variants.", sources: ["https://www.kotak.com/content/dam/Kotak/gsfcfiles/credit-cards/lounge-access-tnc.pdf"], verifiedOn: "2026-12-11"
  }
];

export const SPEND_WINDOWS = [
  { id: "previous_calendar_quarter", label: "Previous calendar quarter" },
  { id: "previous_three_calendar_months", label: "Previous 3 calendar months" },
  { id: "same_calendar_quarter", label: "Same calendar quarter" },
  { id: "previous_calendar_month", label: "Previous calendar month" },
  { id: "billing_cycle", label: "Previous billing cycle" },
];

export const LOUNGE_WINDOW_LABELS = Object.fromEntries(SPEND_WINDOWS.map(({ id, label }) => [id, label]));
