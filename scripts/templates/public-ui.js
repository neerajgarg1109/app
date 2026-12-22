// Enhance the static links in place. The full lists are available without JavaScript.
(() => {
  const nav = document.querySelector('.main-navigation');
  const toggle = nav?.querySelector('.nav-toggle');
  if (toggle) {
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
      toggle.setAttribute('aria-expanded', String(toggle.getAttribute('aria-expanded') !== 'true'));
    });
    nav.addEventListener('keydown', event => {
      if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
        toggle.setAttribute('aria-expanded', 'false');
        toggle.focus();
      }
    });
  }

  const compare = document.querySelector('[data-compare-cards]');
  if (compare) {
    compare.hidden = false;
    compare.addEventListener('click', () => location.assign('/#/cards?mode=compare'));
  }
  function openSection() {
    const section = document.querySelector('.browse-groups details:target');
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
    const update = () => {
      const tokens = words(input.value).split(' ').filter(Boolean);
      let visible = 0;
      for (const {element, text} of items) {
        element.hidden = !tokens.every(token => text.includes(token));
        if (!element.hidden) visible++;
      }
      count.textContent = visible + ' of ' + items.length + ' ' + directory.dataset.directory;
      empty.hidden = visible !== 0;
      reset.disabled = !input.value && !sort?.value;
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
