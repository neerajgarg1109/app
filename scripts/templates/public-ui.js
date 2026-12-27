// Enhance the static links in place. The full lists are available without JavaScript.
(() => {
  const nav = document.querySelector('.main-navigation[data-public-navigation]');
  const mobileMenu = document.querySelector('[data-public-menu]');
  function closeMenu() {
    nav?.classList.remove('is-mobile-open');
    mobileMenu?.setAttribute('aria-expanded', 'false');
  }
  if (nav && mobileMenu) {
    nav.dataset.menuReady = 'true';
    mobileMenu.hidden = false;
    mobileMenu.addEventListener('click', () => {
      const open = nav.classList.toggle('is-mobile-open');
      mobileMenu.setAttribute('aria-expanded', String(open));
    });
    nav.addEventListener('click', event => { if (event.target.closest('a')) closeMenu(); });
    nav.addEventListener('keydown', event => {
      if (event.key === 'Escape' && nav.classList.contains('is-mobile-open')) {
        closeMenu(); mobileMenu.focus();
      }
    });
    document.addEventListener('click', event => {
      if (!event.composedPath().includes(nav) && !event.composedPath().includes(mobileMenu)) closeMenu();
    });
  }

  const searchRoot = document.querySelector('[data-public-search]');
  const searchTrigger = searchRoot?.querySelector('.header-search-toggle');
  const searchPanel = searchRoot?.querySelector('.nav-search-panel');
  const search = window.CardNavigationSearch;
  if (searchTrigger && searchPanel && search) {
    const input = searchRoot.querySelector('input');
    const status = searchPanel.querySelector('[role="status"]');
    const results = searchPanel.querySelector('.nav-search-results');
    const retry = searchPanel.querySelector('.nav-search-retry');
    let cards = null;
    let pending = null;
    let cardLimit = 6;
    let issuerLimit = 4;
    searchRoot.dataset.searchReady = 'true';
    function closeSearch() {
      searchPanel.hidden = true;
      searchRoot.classList.remove('is-open');
      searchTrigger.setAttribute('aria-expanded', 'false');
      input.setAttribute('aria-expanded', 'false');
    }
    function openSearch() {
      closeMenu();
      searchPanel.hidden = false;
      searchRoot.classList.add('is-open');
      searchTrigger.setAttribute('aria-expanded', 'true');
      input.setAttribute('aria-expanded', 'true');
      loadSearch();
      updateSearch();
    }
    function addGroup(title, items, total, url, detail, expand) {
      if (!items.length) return;
      const section = document.createElement('section');
      section.dataset.searchGroup = title.toLowerCase();
      const heading = document.createElement('h2');
      heading.textContent = title;
      const list = document.createElement('ul');
      for (const item of items) {
        const li = document.createElement('li');
        const link = document.createElement('a');
        link.href = url(item);
        link.textContent = item.name;
        if (detail) {
          const small = document.createElement('small');
          small.textContent = detail(item);
          link.append(small);
        }
        li.append(link);
        list.append(li);
      }
      section.append(heading, list);
      if (items.length < total) {
        const more = document.createElement('button');
        more.type = 'button';
        more.textContent = 'Show more ' + title.toLowerCase();
        more.addEventListener('click', () => {
          expand();
          updateSearch();
          const group = [...results.querySelectorAll('section')].find(s => s.querySelector('h2').textContent === title);
          group?.querySelectorAll('a')[items.length]?.focus();
        });
        section.append(more);
      }
      results.append(section);
    }
    function updateSearch() {
      results.replaceChildren();
      if (!cards && !pending && !retry.hidden) {
        status.textContent = 'Card search is unavailable. Retry or use the browse links below.';
        return;
      }
      if (!input.value.trim()) { status.textContent = 'Enter a card or issuer name.'; return; }
      if (!cards) { status.textContent = pending ? 'Loading card search…' : 'Card search is unavailable. Use the browse links below.'; return; }
      const found = search.searchCatalog(cards, input.value, cardLimit, issuerLimit);
      status.textContent = found.cardCount || found.issuerCount
        ? 'Showing ' + found.cards.length + ' of ' + found.cardCount + ' cards and ' + found.issuers.length + ' of ' + found.issuerCount + ' issuers.'
        : 'No matches. Try a shorter card or issuer name.';
      const base = new URL(searchRoot.dataset.cardSearchIndex).origin;
      addGroup('Issuers', found.issuers, found.issuerCount, item => base + '/issuers/' + item.slug + '/', null, () => { issuerLimit += 4; });
      addGroup('Cards', found.cards, found.cardCount, item => base + '/cards/' + encodeURIComponent(item.id) + '/', item => item.issuer, () => { cardLimit += 6; });
    }
    function loadSearch() {
      if (cards || pending) return;
      retry.hidden = true;
      pending = fetch(searchRoot.dataset.cardSearchIndex).then(response => {
        if (!response.ok) throw new Error('Search unavailable');
        return response.json();
      }).then(data => {
        if (!Array.isArray(data)) throw new Error('Invalid search index');
        cards = data;
      }).catch(() => { retry.hidden = false; }).finally(() => { pending = null; updateSearch(); });
    }
    searchTrigger.addEventListener('click', () => {
      if (!searchPanel.hidden) { closeSearch(); return; }
      openSearch();
      input.focus();
    });
    input.addEventListener('focus', openSearch);
    input.addEventListener('input', () => {
      cardLimit = 6; issuerLimit = 4;
      if (!cards && !pending) loadSearch();
      updateSearch();
    });
    input.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown') {
        event.preventDefault();
        results.querySelector('a')?.focus();
      }
    });
    retry.addEventListener('click', () => { loadSearch(); input.focus(); updateSearch(); });
    searchRoot.querySelector('form').addEventListener('submit', event => {
      event.preventDefault();
      results.querySelector('a')?.focus();
    });
    searchRoot.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !searchPanel.hidden) {
        event.preventDefault();
        if (window.matchMedia?.('(max-width: 700px)').matches) searchTrigger.focus();
        else input.focus();
        closeSearch();
      }
    });
    const outside = event => { if (!event.composedPath().includes(searchRoot)) closeSearch(); };
    document.addEventListener('click', outside);
    document.addEventListener('focusin', outside);
  }

  const compare = document.querySelector('[data-compare-cards]');
  if (compare) {
    compare.hidden = false;
    compare.addEventListener('click', () => location.assign('/#/cards?mode=compare'));
  }
  function openSection() {
    let section = document.querySelector('.browse-groups details:target');
    if (!section && location.hash.length > 1) {
      try {
        const candidate = document.getElementById(decodeURIComponent(location.hash.slice(1)));
        if (candidate && candidate.matches('.browse-groups details')) section = candidate;
      } catch {}
    }
    if (section) section.open = true;
  }
  openSection();
  window.addEventListener('hashchange', openSection);

  const words = value => value.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
  for (const directory of document.querySelectorAll('[data-directory]')) {
    const controls = directory.querySelector('.directory-controls');
    if (!controls) continue;
    const input = controls.querySelector('input');
    const reset = controls.querySelector('button');
    const count = controls.querySelector('[role="status"]');
    const empty = controls.querySelector('.directory-empty');
    const sort = controls.querySelector('select');
    const list = directory.querySelector('.grid, ul, .article-grid');
    const items = [...list.children].map((element, index) => ({
      element, index,
      text: words(element.dataset.search || element.textContent),
      fee: element.dataset.fee ? Number(element.dataset.fee) : Infinity,
      name: element.querySelector('h2, a')?.textContent || '',
    }));
    const limit = Number(directory.dataset.initialLimit || 0);
    let expanded = !limit || items.length <= limit;
    let moreWrap = null;
    let moreBtn = null;
    if (!expanded) {
      moreWrap = document.createElement('div');
      moreWrap.className = 'directory-more';
      moreBtn = document.createElement('button');
      moreBtn.type = 'button';
      moreBtn.textContent = 'Show all ' + items.length + ' ' + directory.dataset.directory;
      moreBtn.addEventListener('click', () => { expanded = true; update(); });
      moreWrap.append(moreBtn);
      list.after(moreWrap);
    }
    const update = () => {
      const tokens = words(input.value).split(' ').filter(Boolean);
      const filtering = tokens.length > 0;
      const cap = (expanded || filtering || Boolean(sort?.value)) ? Infinity : limit;
      let matching = 0;
      let visible = 0;
      for (const {element, text} of items) {
        const match = tokens.every(token => text.includes(token));
        if (match) matching++;
        const show = match && matching <= cap;
        element.hidden = !show;
        if (show) visible++;
      }
      count.textContent = visible < matching
        ? 'Showing ' + visible + ' of ' + matching + ' ' + directory.dataset.directory
        : visible + ' of ' + items.length + ' ' + directory.dataset.directory;
      empty.hidden = matching !== 0;
      reset.disabled = !input.value && !sort?.value;
      if (moreWrap) moreWrap.hidden = visible >= matching;
    };
    const reorder = () => {
      const ordered = [...items];
      if (sort?.value === 'fee') ordered.sort((a,b) => a.fee - b.fee || a.index - b.index);
      if (sort?.value === 'name') ordered.sort((a,b) => a.name.localeCompare(b.name, 'en-IN'));
      list.append(...ordered.map(item => item.element));
      update();
    };
    input.addEventListener('input', update);
    sort?.addEventListener('change', reorder);
    reset.addEventListener('click', () => {
      input.value = '';
      if (sort) sort.value = '';
      reorder();
      input.focus();
    });
    controls.hidden = false;
    if (sort?.value) reorder();
    else update();
    // Restore the matching list when returning from a product via Back.
    window.addEventListener('pageshow', e => {
      if (!e.persisted && (input.value || sort?.value)) sort?.value ? reorder() : update();
    });
  }

  // Keep the mobile action clear of the same action in the reading flow.
  const sticky = document.querySelector('.card-page-sticky, .comparison-sticky');
  const inline = document.querySelector('.card-page-actions, .comparison-block#verdict');
  if (sticky && inline && 'IntersectionObserver' in window) {
    sticky.hidden = true;
    const observer = new IntersectionObserver(([entry]) => {
      sticky.hidden = entry.isIntersecting || entry.boundingClientRect.bottom > 0;
    });
    observer.observe(inline);
    // A fragment jump may skip the entire action block between two frames.
    window.addEventListener('hashchange', () => {
      sticky.hidden = inline.getBoundingClientRect().bottom > 0;
    });
  }

  const tables = [...document.querySelectorAll('.table-scroll')];
  function adaptTables() {
    for (const region of tables) {
      const overflow = region.scrollWidth > region.clientWidth + 1;
      if (overflow) {
        region.tabIndex = 0;
        region.setAttribute('role', 'region');
        if (!region.hasAttribute('aria-label')) {
          const label = region.querySelector('caption')?.textContent || region.querySelector('th')?.textContent || 'Data table';
          region.setAttribute('aria-label', label + ' — scroll horizontally');
        }
      } else {
        region.removeAttribute('tabindex');
      }
      region.classList.toggle('is-wide', overflow);
    }
  }
  if (tables.length) {
    adaptTables();
    window.addEventListener('resize', adaptTables);
    document.fonts?.ready.then(adaptTables);
  }

  document.querySelectorAll('[data-copy-link]').forEach(button => {
    button.addEventListener('click', async () => {
      const field = button.nextElementSibling;
      try {
        await navigator.clipboard.writeText(button.dataset.copyLink);
        button.textContent = 'Copied';
        field.hidden = true;
      } catch {
        field.hidden = false;
        field.focus();
        field.select();
      }
    });
  });
})();
