// Exercise the enhanced navigation against generated, crawlable HTML.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { JSDOM } = require('../frontend/node_modules/jsdom');

const build = process.env.CARDIQ_BUILD_DIR || path.join(__dirname, '../frontend/build');
const read = file => fs.readFileSync(path.join(build, file), 'utf8');
const index = JSON.parse(read('card-search-index.json'));

async function checkPage(file) {
  const dom = new JSDOM(read(file), {
    url: 'https://findmybest.cards/', runScripts: 'outside-only',
  });
  const { window } = dom;
  window.fetch = async url => {
    assert.equal(url, 'https://findmybest.cards/card-search-index.json');
    return { ok: true, json: async () => index };
  };
  window.eval(read('card-navigation-search.js'));
  window.eval(read('public-ui.js'));
  const search = window.document.querySelector('.header-search');
  const menu = window.document.querySelector('.header-menu-toggle');
  const nav = window.document.querySelector('.main-navigation');
  const panel = window.document.querySelector('.nav-search-panel');
  const input = search.querySelector('input');
  assert.ok(search.closest('header'));
  assert.ok(menu);
  menu.click();
  assert.equal(menu.getAttribute('aria-expanded'), 'true');
  assert.ok(nav.classList.contains('is-mobile-open'));
  assert.equal(panel.hidden, true);
  input.focus();
  await new Promise(resolve => setTimeout(resolve, 0));
  assert.equal(panel.hidden, false);
  assert.equal(menu.getAttribute('aria-expanded'), 'false');
  assert.equal(window.document.activeElement, input);
  input.value = 'SBI Cashback';
  input.dispatchEvent(new window.Event('input', { bubbles: true }));
  assert.ok(panel.querySelector('a[href$="/cards/sbi-cashback-sbi/"]'));
  input.value = 'Axis super.money';
  input.dispatchEvent(new window.Event('input', { bubbles: true }));
  assert.ok([...panel.querySelectorAll('[data-search-group="cards"] a')]
    .some(link => link.textContent.includes('SUPERMONEY')));
  input.value = 'CUB Kavach';
  input.dispatchEvent(new window.Event('input', { bubbles: true }));
  assert.ok([...panel.querySelectorAll('[data-search-group="cards"] a')]
    .some(link => link.textContent.includes('CUB Kavach')));
  input.value = 'HDFC';
  input.dispatchEvent(new window.Event('input', { bubbles: true }));
  assert.ok(panel.querySelector('a[href$="/issuers/hdfc-bank/"]'));
  assert.equal(panel.querySelectorAll('[data-search-group="cards"] a').length, 6);
  const moreCards = [...panel.querySelectorAll('button')].find(button => button.textContent === 'Show more cards');
  assert.ok(moreCards);
  moreCards.click();
  assert.equal(panel.hidden, false);
  assert.equal(panel.querySelectorAll('.nav-search-results section:last-child a').length, 12);
  assert.equal(window.document.activeElement.tagName, 'A');
  input.value = 'bank';
  input.dispatchEvent(new window.Event('input', { bubbles: true }));
  const moreIssuers = [...panel.querySelectorAll('button')].find(button => button.textContent === 'Show more issuers');
  assert.ok(moreIssuers);
  moreIssuers.click();
  assert.equal(panel.hidden, false);
  assert.equal(panel.querySelectorAll('.nav-search-results section:first-child a').length, 8);
  input.value = 'no-such-card-xyz';
  input.dispatchEvent(new window.Event('input', { bubbles: true }));
  assert.match(panel.querySelector('[role="status"]').textContent, /No matches/);
  const searchToggle = search.querySelector('.header-search-toggle');
  input.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  assert.equal(panel.hidden, true);
  assert.equal(window.document.activeElement, searchToggle);
  const cardsTrigger = nav.querySelector('[data-curtain-trigger="cards"]');
  const cardsCurtain = nav.querySelector('#nav-curtain-cards');
  assert.ok(cardsTrigger && cardsCurtain);
  cardsTrigger.click();
  assert.equal(cardsCurtain.hidden, false);
  cardsTrigger.focus();
  cardsTrigger.dispatchEvent(new window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  assert.equal(cardsCurtain.hidden, true);
  assert.equal(window.document.activeElement, cardsTrigger);
  dom.window.close();
}

(async () => {
  for (const file of ['index.html', 'catalog/index.html', 'cards/sbi-cashback-sbi/index.html',
    'guides/news/index.html']) await checkPage(file);
  console.log('Navigation search passed on homepage, catalogue, card and journal pages.');
})().catch(error => { console.error(error); process.exitCode = 1; });
