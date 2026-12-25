// Shared by the React navigation and the generated, JavaScript-enhanced pages.
(function (root, factory) {
  const search = factory();
  if (typeof module === 'object' && module.exports) module.exports = search;
  else root.CardNavigationSearch = search;
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  const aliases = {
    'SBI Card': 'State Bank of India SBI',
    'American Express India': 'Amex American Express',
    'HDFC Bank': 'Housing Development Finance Corporation',
    'ICICI Bank': 'ICICI',
    'BOBCARD': 'Bank of Baroda BOB',
    'IDFC FIRST Bank': 'IDFC',
  };
  const normalize = value => String(value || '').toLowerCase().normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  const issuerSlug = value => String(value).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

  function searchCatalog(cards, query, limit = 6, issuerLimit = 4) {
    const needle = normalize(query);
    if (!needle) return { cards: [], issuers: [], cardCount: 0, issuerCount: 0 };
    const tokens = needle.split(' ');
    const matches = text => tokens.every(token => text.includes(token));
    const score = (name, text) => name === needle ? 0 : name.startsWith(needle) ? 1
      : name.includes(needle) ? 2 : matches(name) ? 3 : 4;
    const issuers = [...new Set(cards.map(card => card.issuer).filter(Boolean))];
    const cardMatches = cards.flatMap(card => {
      const name = normalize(card.name);
      const text = normalize([card.name, card.issuer, card.id, aliases[card.issuer]].join(' '));
      return matches(text) ? [{ id: card.id, name: card.name, issuer: card.issuer, rank: score(name, text) }] : [];
    }).sort((a, b) => a.rank - b.rank || a.name.localeCompare(b.name, 'en-IN') || a.id.localeCompare(b.id));
    const issuerMatches = issuers.flatMap(issuer => {
      const name = normalize(issuer);
      const text = normalize(issuer + ' ' + (aliases[issuer] || ''));
      return matches(text) ? [{ name: issuer, slug: issuerSlug(issuer), rank: score(name, text) }] : [];
    }).sort((a, b) => a.rank - b.rank || a.name.localeCompare(b.name, 'en-IN'));
    return { cards: cardMatches.slice(0, limit), issuers: issuerMatches.slice(0, issuerLimit),
      cardCount: cardMatches.length, issuerCount: issuerMatches.length };
  }
  return { searchCatalog, issuerSlug, normalize };
});
