const fs = require("fs");
const path = require("path");

const source = path.resolve(__dirname, "../../backend/cards_catalog.json");
const destination = path.resolve(__dirname, "../public/cards-catalog.json");
const summaryDestination = path.resolve(__dirname, "../public/cards-catalog-summary.json");

const summaryFields = new Set([
  "id", "name", "issuer", "tagline", "network", "palette", "accent", "annualFee", "annualFeeAmount",
  "joiningFee", "joiningFeeAmount", "lifetimeFree", "rewardLine", "bestFor", "feeType", "minSpend", "creditReq", "rating",
  "verifiedOn", "applicationsOpen", "secured", "active", "coBrandPartner", "imageUrl", "highlights", "exclusions", "termsNote",
  "editorial", "recommendationEligible", "applyUrl", "homepagePlacement", "rewardCalculationNote", "availabilityNote",
  "verifiedRewardTerms", "verifiedLoungeTerms", "loungeBenefits",
]);

const cards = JSON.parse(fs.readFileSync(source, "utf8"));
if (!Array.isArray(cards) || cards.length === 0) {
  throw new Error("Backend card catalogue is empty or invalid");
}

fs.writeFileSync(destination, `${JSON.stringify(cards)}\n`, "utf8");
const summaries = cards.map((card) => {
  const summary = Object.fromEntries(Object.entries(card).filter(([key]) => summaryFields.has(key)));
  if (summary.editorial) {
    summary.editorial = summary.editorial.summary ? { summary: summary.editorial.summary } : {};
  }
  return summary;
});
fs.writeFileSync(summaryDestination, `${JSON.stringify(summaries)}\n`, "utf8");
// Keep the initial landing-page counts in sync with the published catalogue.
const statsDestination = path.resolve(__dirname, "../src/data/catalogStats.json");
const stats = { cards: cards.length, issuers: new Set(cards.map(card => card.issuer).filter(Boolean)).size };
fs.writeFileSync(statsDestination, `${JSON.stringify(stats, null, 2)}\n`, "utf8");
// Keep artwork available for historical result payloads that predate an image import.
const artworkDestination = path.resolve(__dirname, "../src/data/cardArtwork.json");
const artwork = Object.fromEntries(cards.filter(card => card.imageUrl).map(card => [card.id, card.imageUrl]));
fs.writeFileSync(artworkDestination, `${JSON.stringify(artwork, null, 2)}\n`, "utf8");
console.log(`Generated static full and summary fallbacks with ${cards.length} cards.`);
