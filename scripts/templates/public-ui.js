// Enhance the static links in place. The full lists are available without JavaScript.
(() => {
  const topbar = document.querySelector('[data-site-topbar]');
  const backdrop = document.querySelector('[data-nav-backdrop]');
  const nav = document.querySelector('.main-navigation[data-public-navigation]');
  const mobileMenu = document.querySelector('[data-public-menu]');
  const mobileBack = nav?.querySelector('[data-mobile-back]');
  const mobileClose = nav?.querySelector('[data-mobile-close]');
  const searchRoot = document.querySelector('[data-public-search]');
  const searchTrigger = searchRoot?.querySelector('.header-search-toggle');
  const searchCurtain = searchRoot?.querySelector('#nav-search-curtain');
  const searchClose = searchRoot?.querySelector('[data-search-close]');
  const searchPanel = searchRoot?.querySelector('.nav-search-panel');
  const quickLinks = searchRoot?.querySelector('.nav-search-quicklinks');
  const isMobile = () => Boolean(window.matchMedia?.('(max-width: 919px)').matches);

  let activeCurtain = null;
  let curtainOpenedAt = 0;
  let openTimer = null;
  let closeTimer = null;

  function clearTimers() {
    clearTimeout(openTimer);
    clearTimeout(closeTimer);
    openTimer = null;
    closeTimer = null;
  }

  function syncTopbarState() {
    const searchOpen = Boolean(searchCurtain && !searchCurtain.hidden);
    const anyCurtain = Boolean(activeCurtain || searchOpen);
    topbar?.classList.toggle('has-open-curtain', anyCurtain);
    if (backdrop) backdrop.hidden = !anyCurtain;
  }

  function closeCurtains() {
    clearTimers();
    if (!nav) return;
    nav.querySelectorAll('[data-curtain-trigger]').forEach(trigger => {
      trigger.classList.remove('is-open');
      trigger.setAttribute('aria-expanded', 'false');
    });
    nav.querySelectorAll('[data-curtain-panel]').forEach(panel => {
      if (!nav.classList.contains('is-mobile-open')) panel.hidden = true;
    });
    activeCurtain = null;
    syncTopbarState();
  }

  function openCurtain(key, viaHover = false) {
    if (!nav || isMobile()) return;
    clearTimers();
    closeSearch();
    activeCurtain = key;
    curtainOpenedAt = viaHover ? Date.now() : 0;
    nav.querySelectorAll('[data-curtain-trigger]').forEach(trigger => {
      const match = trigger.dataset.curtainTrigger === key;
      trigger.classList.toggle('is-open', match);
      trigger.setAttribute('aria-expanded', String(match));
    });
    nav.querySelectorAll('[data-curtain-panel]').forEach(panel => {
      panel.hidden = panel.dataset.curtainPanel !== key;
    });
    syncTopbarState();
  }

  function resetMobileView() {
    if (!nav) return;
    delete nav.dataset.mobileView;
    if (mobileBack) mobileBack.hidden = true;
    nav.querySelectorAll('[data-curtain-panel]').forEach(panel => { panel.hidden = true; });
  }

  function closeMenu() {
    if (!nav) return;
    nav.classList.remove('is-mobile-open');
    document.body.classList.remove('nav-scroll-lock');
    mobileMenu?.setAttribute('aria-expanded', 'false');
    resetMobileView();
    closeCurtains();
  }

  function openMobileGroup(key) {
    if (!nav) return;
    nav.dataset.mobileView = key;
    if (mobileBack) mobileBack.hidden = false;
    nav.querySelectorAll('[data-curtain-panel]').forEach(panel => {
      panel.hidden = panel.dataset.curtainPanel !== key;
    });
    nav.scrollTop = 0;
  }

  let closeSearch = () => {};

  if (nav && mobileMenu) {
    nav.dataset.menuReady = 'true';
    mobileMenu.hidden = false;
    mobileMenu.addEventListener('click', () => {
      closeSearch();
      const open = nav.classList.toggle('is-mobile-open');
      document.body.classList.toggle('nav-scroll-lock', open);
      mobileMenu.setAttribute('aria-expanded', String(open));
      if (!open) resetMobileView();
      else closeCurtains();
    });
    mobileClose?.addEventListener('click', () => {
      closeMenu();
      mobileMenu.focus();
    });
    mobileBack?.addEventListener('click', () => resetMobileView());

    nav.querySelectorAll('[data-nav-group]').forEach(group => {
      const key = group.dataset.navGroup;
      const trigger = group.querySelector('[data-curtain-trigger]');
      group.addEventListener('mouseenter', () => {
        if (isMobile()) return;
        clearTimeout(closeTimer);
        openTimer = setTimeout(() => openCurtain(key, true), 70);
      });
      group.addEventListener('mouseleave', () => {
        if (isMobile()) return;
        clearTimeout(openTimer);
        closeTimer = setTimeout(closeCurtains, 140);
      });
      trigger?.addEventListener('click', event => {
        event.preventDefault();
        if (nav.classList.contains('is-mobile-open')) {
          openMobileGroup(key);
          return;
        }
        if (activeCurtain === key) {
          if (curtainOpenedAt && Date.now() - curtainOpenedAt < 450) {
            curtainOpenedAt = 0;
            return;
          }
          closeCurtains();
        } else {
          openCurtain(key, false);
        }
      });
    });

    nav.addEventListener('click', event => {
      const link = event.target.closest('a');
      if (link && !link.hasAttribute('data-curtain-trigger')) closeMenu();
    });
    document.addEventListener('keydown', event => {
      if (event.key !== 'Escape') return;
      if (nav.classList.contains('is-mobile-open')) {
        event.preventDefault();
        closeMenu();
        mobileMenu.focus();
      } else if (activeCurtain) {
        event.preventDefault();
        const trigger = nav.querySelector(`[data-curtain-trigger="${activeCurtain}"]`);
        closeCurtains();
        if (nav.contains(document.activeElement)) trigger?.focus();
      }
    });
    document.addEventListener('click', event => {
      if (topbar && !event.composedPath().includes(topbar) && !event.composedPath().includes(mobileMenu)) {
        closeCurtains();
      }
    });
    window.addEventListener('resize', () => {
      if (!isMobile() && nav.classList.contains('is-mobile-open')) closeMenu();
    });
  }

  backdrop?.addEventListener('click', () => {
    closeCurtains();
    closeSearch();
  });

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

    closeSearch = () => {
      if (searchCurtain) searchCurtain.hidden = true;
      searchPanel.hidden = true;
      searchRoot.classList.remove('is-open');
      searchTrigger.setAttribute('aria-expanded', 'false');
      input.setAttribute('aria-expanded', 'false');
      syncTopbarState();
    };
    function openSearch() {
      closeMenu();
      closeCurtains();
      if (searchCurtain) searchCurtain.hidden = false;
      searchPanel.hidden = false;
      searchRoot.classList.add('is-open');
      searchTrigger.setAttribute('aria-expanded', 'true');
      input.setAttribute('aria-expanded', 'true');
      loadSearch();
      updateSearch();
      syncTopbarState();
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
      const hasQuery = Boolean(input.value.trim());
      if (quickLinks) quickLinks.hidden = hasQuery;
      if (!cards && !pending && !retry.hidden) {
        status.textContent = 'Card search is unavailable. Retry or use the browse links below.';
        return;
      }
      if (!hasQuery) { status.textContent = 'Enter a card or issuer name.'; return; }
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
      if (searchCurtain && !searchCurtain.hidden) { closeSearch(); searchTrigger.focus(); return; }
      if (!searchPanel.hidden && !searchCurtain) { closeSearch(); return; }
      openSearch();
      input.focus();
    });
    searchClose?.addEventListener('click', () => {
      closeSearch();
      searchTrigger.focus();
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
        closeSearch();
        searchTrigger.focus();
      }
    });
    const outside = event => { if (!event.composedPath().includes(searchRoot)) closeSearch(); };
    document.addEventListener('click', outside);
    document.addEventListener('focusin', event => {
      if (searchCurtain && !searchCurtain.hidden && !event.composedPath().includes(searchRoot)) closeSearch();
    });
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
    const reset = controls.querySelector('.directory-info button') || controls.querySelector('button');
    const count = controls.querySelector('[role="status"]');
    const empty = controls.querySelector('.directory-empty');
    const sort = controls.querySelector('select');
    const filterWrap = controls.querySelector('[data-dir-filters]');
    const filterBtns = filterWrap ? [...filterWrap.querySelectorAll('[data-dir-filter]')] : [];
    const list = directory.querySelector('.grid, ul, .article-grid');
    const items = [...list.children].map((element, index) => ({
      element, index,
      text: words(element.dataset.search || element.textContent),
      tags: (element.dataset.tags || '').split(/\s+/).filter(Boolean),
      fee: element.dataset.fee ? Number(element.dataset.fee) : Infinity,
      name: element.querySelector('h2, a')?.textContent || '',
    }));
    const limit = Number(directory.dataset.initialLimit || 0);
    let expanded = !limit || items.length <= limit;
    let activeFilter = 'all';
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
      const filtering = tokens.length > 0 || activeFilter !== 'all';
      const cap = (expanded || filtering || Boolean(sort?.value)) ? Infinity : limit;
      let matching = 0;
      let visible = 0;
      for (const {element, text, tags} of items) {
        const tagOk = activeFilter === 'all' || tags.includes(activeFilter);
        const match = tagOk && tokens.every(token => text.includes(token));
        if (match) matching++;
        const show = match && matching <= cap;
        element.hidden = !show;
        if (show) visible++;
      }
      count.textContent = visible < matching
        ? 'Showing ' + visible + ' of ' + matching + ' ' + directory.dataset.directory
        : visible + ' of ' + items.length + ' ' + directory.dataset.directory;
      empty.hidden = matching !== 0;
      reset.disabled = !input.value && !sort?.value && activeFilter === 'all';
      if (moreWrap) moreWrap.hidden = visible >= matching;
    };
    const reorder = () => {
      const ordered = [...items];
      if (sort?.value === 'fee') ordered.sort((a,b) => a.fee - b.fee || a.index - b.index);
      if (sort?.value === 'name') ordered.sort((a,b) => a.name.localeCompare(b.name, 'en-IN'));
      list.append(...ordered.map(item => item.element));
      update();
    };
    if (filterWrap && filterBtns.length) {
      filterWrap.hidden = false;
      for (const btn of filterBtns) {
        btn.addEventListener('click', () => {
          activeFilter = btn.dataset.dirFilter || 'all';
          for (const other of filterBtns) other.setAttribute('aria-pressed', String(other === btn));
          update();
        });
      }
    }
    input.addEventListener('input', update);
    sort?.addEventListener('change', reorder);
    reset.addEventListener('click', () => {
      input.value = '';
      if (sort) sort.value = '';
      if (filterBtns.length) {
        activeFilter = 'all';
        for (const btn of filterBtns) btn.setAttribute('aria-pressed', String(btn.dataset.dirFilter === 'all'));
      }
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

  document.querySelectorAll('[data-mcc-directory]').forEach(section => {
    const chips = section.querySelector('.mcc-filter-chips');
    const rows = [...section.querySelectorAll('.mcc-ref-table tbody tr')];
    const showMore = section.querySelector('[data-mcc-show-more]');
    const countEl = section.querySelector('[data-mcc-count]');
    if (!chips || !rows.length) return;
    const PREVIEW_LIMIT = 12;
    let activeFilter = 'all';
    let expanded = false;
    chips.hidden = false;

    const matchesFilter = row => {
      if (activeFilter === 'all') return true;
      const risk = row.dataset.mccRisk || '';
      const bucket = (row.dataset.mccBucket || '').toLowerCase();
      if (activeFilter === 'watchout') return risk !== 'standard';
      if (activeFilter === 'fuel') return bucket === 'fuel';
      if (activeFilter === 'utilities') return bucket === 'utilities' || bucket === 'telecom';
      if (activeFilter === 'rent') return bucket === 'rent';
      if (activeFilter === 'grocery-dining') return bucket === 'grocery' || bucket === 'dining';
      if (activeFilter === 'edu-tax') return bucket === 'education' || bucket === 'government' || bucket === 'insurance';
      return true;
    };

    const render = () => {
      const cap = (expanded || activeFilter !== 'all') ? Infinity : PREVIEW_LIMIT;
      let matching = 0;
      let shown = 0;
      for (const row of rows) {
        const hit = matchesFilter(row);
        if (hit) matching++;
        const show = hit && matching <= cap;
        row.hidden = !show;
        if (show) shown++;
      }
      chips.querySelectorAll('button').forEach(btn => {
        btn.setAttribute('aria-pressed', String(btn.dataset.mccFilter === activeFilter));
      });
      if (countEl) {
        countEl.textContent = shown < matching
          ? `Showing ${shown} of ${matching} codes`
          : `${matching} ${matching === 1 ? 'code' : 'codes'}`;
      }
      if (showMore) {
        showMore.hidden = activeFilter !== 'all' || expanded || matching <= PREVIEW_LIMIT;
        showMore.textContent = `Show all ${rows.length} codes`;
      }
    };

    chips.addEventListener('click', event => {
      const btn = event.target.closest('button[data-mcc-filter]');
      if (!btn) return;
      activeFilter = btn.dataset.mccFilter;
      render();
    });
    showMore?.addEventListener('click', () => { expanded = true; render(); });
    render();
  });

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
