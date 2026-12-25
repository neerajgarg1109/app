const categories = require("../data/cardCategories.json");

// A term like "rent" must not match "current", or "secured" match "unsecured".
const rules = new Map(categories.map((definition) => {
  const keywords = (definition.keywords || []).map((word) => word.replace(/[.*+?^$()|[\]\\]/g, "\\$&"));
  const pattern = keywords.length ? new RegExp("\\b(?:" + keywords.join("|") + ")s?\\b", "i") : null;
  return [definition.id, { ...definition, pattern }];
}));

// These pages explicitly compare restrictions as well as positive earning rules.
const termsCategories = new Set(["rent", "insurance", "education"]);
const negativeClause = /\b(?:no (?:cashback|rewards?|points?|bluchips|lounge)|earn(?:s)? (?:no|none)|not (?:earn|eligible|qualify)|excluded|excludes?|discontinued|check issuer fees)\b/i;

function lifetimeFree(card) {
  return card.annualFeeAmount === 0 && card.joiningFeeAmount === 0 && card.lifetimeFree !== false
    && !/waiv|offer|first[- ]year|current|physical|limited[- ]period/i.test([card.annualFee, card.joiningFee].join(" "));
}

function matchesCategory(card, category) {
  const rule = rules.get(category);
  if (!rule) return true;
  if (category === "lifetime-free") return lifetimeFree(card);
  if (category === "secured") return card.secured === true;
  if (category === "student") return card.secured === true && card.creditReq === "new" && lifetimeFree(card);
  if (category === "beginner") return card.secured === true || ["new", "fair"].includes(card.creditReq);
  if (rule.annualFeeMax != null) return card.annualFeeAmount != null && card.annualFeeAmount <= rule.annualFeeMax;
  if (rule.annualFeeMin != null) return card.annualFeeAmount != null && card.annualFeeAmount >= rule.annualFeeMin;

  const highlights = card.highlights || [];
  if (category === "domestic-lounge" || category === "international-lounge") {
    const lounge = [...(card.loungeBenefits || []), ...highlights.filter(line => /lounge/i.test(line))].join(" ");
    if (card.active === false || card.applicationsOpen === false || !/lounge/i.test(lounge) || /discontinued|no lounge|not eligible|none/i.test(lounge)) return false;
  }
  const details = [card.rewardLine, ...highlights].filter(Boolean);
  if (termsCategories.has(category)) {
    return [...details, ...(card.exclusions || [])].some(line => rule.pattern.test(line));
  }

  // Keep positive clauses in mixed notices such as "2X on groceries; fuel is excluded".
  const benefits = details.flatMap(line => line.split(/;|[.!?]\s+/)).filter(clause => !negativeClause.test(clause));
  const text = [card.name, card.network, ...(card.bestFor || []), ...benefits].join(" ");
  if (rule.coBranded) return Boolean(card.coBrandPartner) || /\bco[- ]brand/i.test(text);
  if (rule.fintech) return /fintech|kredit\.?pe|salaryse|zaggle|onecard|scapia|super\.money|paisabazaar|kiwi|niyo|jupiter|novio|\bzet\b/i.test([card.coBrandPartner, text].join(" "));
  return rule.pattern.test(text);
}

module.exports = { matchesCategory };
