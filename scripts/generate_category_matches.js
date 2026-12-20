const fs = require("node:fs");
const categories = require("../frontend/src/data/cardCategories.json");
const { matchesCategory } = require("../frontend/src/utils/categoryMatch");

// Use the same catalogue snapshot and matching rules for every static category.
const cards = JSON.parse(fs.readFileSync(0, "utf8"));
const matches = Object.fromEntries(categories.map(({ id }) => [
  id, cards.filter(card => matchesCategory(card, id)).map(card => card.id),
]));
process.stdout.write(JSON.stringify(matches));
